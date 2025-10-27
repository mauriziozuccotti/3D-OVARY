"""
This code extract the 3D coordinates of follicle tag centers
"""
import cv2
import os
import imageio
import pandas as pd
from tqdm import tqdm
import numpy as np


# Load TIFF images from a folder
def load_tiff_images(folder_path):
    images = []
    for file_name in sorted(os.listdir(folder_path)):
        if file_name.endswith('.tiff') or file_name.endswith('.tif'):
            image_path = os.path.join(folder_path, file_name)
            image = imageio.imread(image_path)
            images.append(image)
    return images

# Define color ranges for tag detection
def compute_color_range(rgb):
    """
    Compute lower and upper color bounds for a given RGB color.
    """
    lower_bound = np.maximum(rgb - 5, 0)
    upper_bound = np.minimum(rgb + 5, 255)
    return (lower_bound.astype(np.uint8), upper_bound.astype(np.uint8))

def detect_colored_tags(image, color_ranges, save_masks=False, output_folder=None):
    """
    Detect colored tags in a 2D image using watershed segmentation.
    """
    if len(image.shape) == 2 or image.shape[2] == 1:
        bgr_image = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
    else:
        bgr_image = image

    if bgr_image.dtype != np.uint8:
        bgr_image = np.uint8(bgr_image)

    tag_info = []

    for color_code, (lower_color, upper_color) in color_ranges.items():
        mask = cv2.inRange(bgr_image, lower_color, upper_color)

        if save_masks and output_folder:
            mask_path = os.path.join(output_folder, f'mask_{color_code}.png')
            cv2.imwrite(mask_path, mask)

        kernel = np.ones((5, 5), np.uint8)
        sure_bg = cv2.dilate(mask, kernel, iterations=3)
        dist_transform = cv2.distanceTransform(mask, cv2.DIST_L2, 5)
        ret, sure_fg = cv2.threshold(dist_transform, 0.6 * dist_transform.max(), 255, 0)  
        
        sure_fg = np.uint8(sure_fg)
        unknown = cv2.subtract(sure_bg, sure_fg)

        sure_fg = np.uint8(sure_fg)
        
        ret, markers = cv2.connectedComponents(sure_fg, connectivity=8)
        markers = markers + 1
        markers[unknown == 255] = 0

        markers = cv2.watershed(bgr_image, markers)
        bgr_image[markers == -1] = [255, 0, 0]

        contours, _ = cv2.findContours(sure_fg, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        for contour in contours:
            x, y, w, h = cv2.boundingRect(contour)
            cx = x + w // 2
            cy = y + h // 2
            tag_info.append((color_code, cx, cy, w, h))

    return tag_info

def calculate_iou(boxA, boxB):
    """
    Calculate the Intersection over Union (IoU) of two bounding boxes.
    """
    xA = max(boxA[0], boxB[0])
    yA = max(boxA[1], boxB[1])
    xB = min(boxA[0] + boxA[2], boxB[0] + boxB[2])
    yB = min(boxA[1] + boxA[3], boxB[1] + boxB[3])

    interArea = max(0, xB - xA) * max(0, yB - yA)
    boxAArea = boxA[2] * boxA[3]
    boxBArea = boxB[2] * boxB[3]

    iou = interArea / float(boxAArea + boxBArea - interArea)
    return iou


def get_3d_coordinates(images, color_ranges, overlap_threshold=0.01):
    """
    Extract 3D coordinates of colored tags from a sequence of images.
    """
    tag_dict = {}
    for z, image in tqdm(enumerate(images), total=len(images), desc="Processing Slices"):
        tag_info = detect_colored_tags(image, color_ranges)
        for color_code, cx, cy, w, h in tag_info:
            overlap_found = False
            for (prev_color_code, prev_cx, prev_cy, prev_w, prev_h), (z_min, z_max) in tag_dict.items():
                if color_code == prev_color_code:
                    boxA = (cx - w // 2, cy - h // 2, w, h)
                    boxB = (prev_cx - prev_w // 2, prev_cy - prev_h // 2, prev_w, prev_h)
                    
                    iou = calculate_iou(boxA, boxB)
                    if iou > overlap_threshold:
                        overlap_found = True
                        tag_dict[(prev_color_code, prev_cx, prev_cy, prev_w, prev_h)][1] = z + 1
                        break
            if not overlap_found:
                tag_dict[(color_code, cx, cy, w, h)] = [z + 1, z + 1]
    return tag_dict

def save_to_csv(tag_dict, output_file, center_x, center_y, center_z):
    """
        Save the 3D coordinates to a CSV file with centered coordinates.
    """
    rows = []
    for (color_name, x, y, w, h), (z_min, z_max) in tag_dict.items():
        z_center = (z_min + z_max) // 2

        # Coordinate centrate rispetto al centro del volume
        x_centered = x - center_x
        y_centered = y - center_y
        z_centered = z_center - center_z

        rows.append([
            color_name, x, y, z_center,  
            x_centered, y_centered, z_centered,  
            w, h, z_min, z_max
        ])

    df = pd.DataFrame(rows, columns=[
        'color_name', 'x_orig', 'y_orig', 'z_orig',
        'x_centered', 'y_centered', 'z_centered',
        'w', 'h', 'z_min', 'z_max'
    ])
    df = df.sort_values(by='color_name')
    df.to_csv(output_file, index=False)

# === MAIN ===
# Define paths
folder_path = '/path/to/your/data_directory'
output_csv = '/path/to/your/data_directory/coord_tot.csv'

# Load images
images = load_tiff_images(folder_path)

# Compute center of the volume
H, W = images[0].shape[:2]
D = len(images)
center_x, center_y, center_z = W // 2, H // 2, D // 2

# Define tag RGB colors and compute ranges (define the colors used for tagging)
rgb_colors = {
    'T3': np.array([148, 55, 255]),
    'T4': np.array([118, 214, 255]),
    'T5': np.array([255, 38, 0]),
    'T6': np.array([255, 138, 216]),
    'T7': np.array([0, 250, 0]),
    'T8': np.array([255, 147, 0]),
    'CL': np.array([255, 255, 0]),
    'ZPR': np.array([148, 22, 81])
}
color_ranges = {color_name: compute_color_range(rgb) for color_name, rgb in rgb_colors.items()}

# 3D coordinate extraction
tag_dict = get_3d_coordinates(images, color_ranges, overlap_threshold=0.01)

# Save coordinates to CSV
save_to_csv(tag_dict, output_csv, center_x, center_y, center_z)
