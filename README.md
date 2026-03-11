# Automated-Agronomic-Nutrition-Reports

# Soil Nutrition Report Generator

> Automated precision agriculture tool that generates professional PDF reports with georeferenced
> nutrient distribution maps and variable-rate fertilizer recommendations from soil lab analyses
> and management zone shapefiles.

## The Problem

In tropical agriculture (particularly Brazilian *cerrado* farming), soil fertility management is
one of the largest cost drivers. A single farm can spend **$50,000–$200,000/year** on limestone,
gypsum, phosphorus, and potassium amendments. Without zone-specific prescriptions, farmers either:

- **Over-apply** amendments uniformly — wasting inputs on zones that don't need them
- **Under-apply** on deficient zones — reducing yields by 15–30%
- **Use a single calculation method** — missing nuances that different agronomic formulas reveal

The typical workflow involves: collecting soil samples across management zones → sending to a lab →
receiving results in spreadsheets → manually calculating 10+ fertilizer formulas per zone →
manually creating maps in GIS software → compiling into a client-facing report. This process
takes **2–3 days per farm** for an agronomist.

## The Solution

This script **automates the entire pipeline in one execution**: spatial data loading → lab result
integration → 10 agronomic formula calculations → 25+ page professional PDF with classified
nutrient maps and variable-rate recommendation maps — reducing report generation from days to
**under 60 seconds**.

### Features

| Feature | Description |
|---|---|
| **Multi-source data ingestion** | Accepts shapefiles + Excel, shapefiles + GeoJSON/metadata, or shapefiles + direct lab data injection |
| **10 fertilizer formulas** | 3 limestone methods, 4 gypsum methods, phosphorus with clay correction, 2 potassium methods |
| **Classified nutrient maps** | 5-level agronomic classification (Very Low → High) with configurable thresholds from reference tables |
| **Continuous fallback** | Auto-switches to gradient colorbars when classification thresholds are unavailable |
| **Cartographic elements** | North arrow, dynamic scale bar, zone labels, summary statistics box |
| **Multi-method comparison** | Side-by-side recommendation maps let agronomists compare approaches (e.g., base saturation vs Ca+Mg for limestone) |
| **Data validation** | Explicit errors for unmapped zones, missing columns, null critical values — no silent failures |
| **CRS handling** | Auto-detects/assumes WGS84, reprojects to SIRGAS 2000 / UTM for metric area calculations |

### Agronomic Formulas Implemented

| Amendment | Method | Formula |
|---|---|---|
| Limestone | Ca+Mg deficit | $\text{Limestone} = \max(0,\; (4 - (Ca + Mg)) \times 1000)$ kg/ha |
| Limestone | Base saturation | $\text{Limestone} = \frac{(V_2 - V_1) \times CTC}{PRNT} \times 100$ kg/ha |
| Limestone | Ca saturation | $\text{Limestone} = (Ca_2 - Ca_1) \times 5.6 \times CTC \times \frac{CaO}{100} \div \frac{PRNT}{100}$ kg/ha |
| Gypsum | Base saturation v1 | $\text{Gypsum} = 1000 \times \frac{(V_t - V_1) \times CTC}{50}$ kg/ha |
| Gypsum | Sulfur × Clay | $\text{Gypsum} = S_{desired} \times \text{Clay}\%$ kg/ha |
| Gypsum | Cation balance | $\text{Gypsum} = \max(0,\; 1000 \times (0.6 \times \Sigma\text{Cations} - Ca) \times 6.4)$ kg/ha |
| Phosphorus | Clay-corrected | $P_2O_5 = \frac{(P_{des} - P_{cur}) \times CT}{fertilizer\% / 100}$ kg/ha |
| Potassium | Fixed 3% CTC | $K_2O = (0.03 \times CTC - K_{cmol}) \times 942$ kg/ha |
| Potassium | Variable % CTC | $K_2O = (K\%_{des}/100 \times CTC - K_{cmol}) \times 1600$ kg/ha |

### Sample Output Pages

The script generates a multi-page PDF including:
1. **Soil Collection Map** — Management zones with sample points and area summary
2. **Nutrient Maps (×13)** — Ca, Mg, K, S, P, organic matter, clay, base saturation, Zn, Cu, B, Fe, Mn
3. **Recommendation Maps (×9)** — One per formula with per-zone rates, totals, and equation reference
4. **Summary Grid** — 2×3 overview of key recommendations with tonnage totals

## Tech Stack

`Python` · `GeoPandas` · `Matplotlib` · `NumPy` · `Pandas` · `openpyxl`

## Usage

```bash
pip install geopandas matplotlib numpy pandas openpyxl
python soil_nutrition_report.py
