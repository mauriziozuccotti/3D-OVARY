# Code for Ovarian 3D Blender Visualization and Folliculogenesis Mathematical Modeling

[![PDF](https://img.shields.io/badge/⬇️-PDF-yellow)](https://www.biorxiv.org/content/10.1101/2025.10.29.685326v1.full.pdf)
[![bioRxiv](https://img.shields.io/badge/bioRxiv-2025.10.29.685326-red)](https://doi.org/10.1101/2025.10.29.685326)

This repository contains a collection of scripts developed for the 3D Blender Visualization and mathematical modeling of folliculogenesis, as presented in the associated publication.

---

## Associated Publication

- **Title:** NanoCT-confocal mapping of mouse ovaries reveals lifespan-persistent symmetric organizational rules of primary-to-preovulatory follicles
- **Authors:** Fiorentino G., Fantinato A., Parrilli A., Marzi T.,
Alippi C., Bellazzi R., Rienzi L., Ubaldi F.M., Vaiarelli A., Brazzale G.,
Merico V., Rebuzzini P., Cimadomo D., Garagna S.,
Zuccotti M.

---
## Repository Organization and Execution Environments

The repository is organized into independent modules operating in two distinct environments:

### Blender-based 3D reconstruction and spatial analysis
These modules must be executed within Blender using its built-in Python environment.
1. **3D follicle coordinates extraction (command-line preprocessing)**
   - Script: `1_map_x_y_z_coordinates.py`
   - Input: annotated TIFF image stacks


2. **Ovary reconstruction and boundary definition**
   - Script: `2_ovary_reconstruct_and_boundary.py`


3. **Spatial axis sectioning (A–P, D–V)**
   - Script: `3_Sectioning_AP_DV_axes.py`


4. **Ellipsoid-based spatial analysis**
   - Script: `4_25_ellipsoid.py`

### Command-line mathematical modeling and statistical validation
These scripts are executed in a standard Python environment.
5. **Mathematical modeling and validation**
   - Script: `5_mathematical_model_and_validation.py`


6. **Axis-based statistical analysis (A-P / D-V comparison)**
   - Script: `6_AP_or_DV_models_validation_and_statistics.py`

**Input formats:**
- Blender modules: spatial coordinates extracted from TIFF stacks  
- Modeling modules: manually defined numerical matrices  

**Note:**
Matrices are defined within the scripts to ensure reproducibility without external dependencies.


---
## Environment Setup and Requirements
We  recommend using provided environment configuration by running the following command:

### Blender Environment Setup (version 4.2 or later)
Create the environment opening the file `Blender_in_Micrometers.blend` (File>Open>...)

### Code Execution
Navigate to the Scripting workspace to run the Blender-based scripts using the UI.


### Python Environment Setup
```bash
python -m venv ovary_env
source ovary_env/bin/activate   # Linux/Mac
# ovary_env\Scripts\activate    # Windows
```

### Required Libraries
- Coordinates extraction (1)
```bash
pip install -r requirements_detect_dot_coord.txt
```

- Mathematical model (5, 6)
```bash
pip install -r requirements_mathematical_model.txt
```

### Code Execution
Command-line scripts can be executed using the following command:
```bash
python <script_name.py>
```
---
## Tools and Usage

Each script includes:
- Execution instructions
- Input/output specifications

---
## Supplementary Data
This file contains the numerical results underlying the graphs and charts presented in the main figures
