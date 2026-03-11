
import geopandas as gpd
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.patheffects as pe
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.backends.backend_pdf import PdfPages
import numpy as np
import os

os.environ["SHAPE_RESTORE_SHX"] = "YES"

# ══════════════════════════════════════════════════════════════════════════════
# 1. COLOR PALETTE & GLOBAL STYLE
# ══════════════════════════════════════════════════════════════════════════════
PRIMARY   = "#2c3e50"
DARK      = "#1a252f"
LIGHT     = "#5dade2"
PALE      = "#eaf2f8"
ACCENT    = "#e74c3c"
GRAY      = "#dcdcdc"
GRAY_DARK = "#555555"

COLOR_RAMP = [PALE, "#aed6f1", LIGHT, "#2e86c1", "#1b4f72", DARK]
REPORT_CMAP = LinearSegmentedColormap.from_list("report_blue", COLOR_RAMP, N=256)

# 5-level agronomic classification: Very Low (red) → High (green)
NUTRITION_COLORS = ["#E66262", "#EB9845", "#FFFF62", "#97F03F", "#3AA63A"]
NUTRITION_CMAP   = mcolors.ListedColormap(NUTRITION_COLORS)

# Distinct hues for zone identification
ZONE_PALETTE = [
    "#5dade2", "#7ecfc0", "#f4a261", "#6fa8dc", "#e06c75",
    "#9788CA", "#f7c948", "#b07cc6", "#6bcb77", "#ff6b6b",
    "#4ecdc4", "#ffe66d", "#a29bfe", "#fd79a8", "#55efc4",
    "#74b9ff", "#ffeaa7", "#dfe6e9", "#fab1a0", "#81ecec",
]

A4_PORTRAIT = (8.27, 11.69)

# ══════════════════════════════════════════════════════════════════════════════
# 2. FILE PATHS — CONFIGURE PER PROJECT
# ══════════════════════════════════════════════════════════════════════════════
AREAS_PATH     = r"data/sample/zones_areas.shp"
POINTS_PATH    = r"data/sample/zones_points.shp"
BOUNDARY_PATH  = r"data/sample/zones_boundary.shp"
SHAPEFILE_PATH = AREAS_PATH
NUTR_LIST_PATH = r"data/sample/nutrients_classification.xlsx"
OUTPUT_PDF     = r"outputs/Soil_Nutrition_Report.pdf"

EXCEL_PATH      = None
LAI_PATH        = None
GEOJSON_PATH    = None
METADATA_PATH   = None
LOGO_PATH       = None

# ══════════════════════════════════════════════════════════════════════════════
# 3. AGRONOMIC EQUATION CONFIGURATION
# ══════════════════════════════════════════════════════════════════════════════
DEPTH_LAYER         = "0.0-0.2m"
P_EXTRACTION_METHOD = "Mehlich-1"

LIMESTONE_CONFIG  = {"V_desired": 80, "Ca_sat_desired": 50, "PRNT": 75, "CaO_content": 32}
GYPSUM_CONFIG     = {"V_target": 60, "S_desired": 32}
PHOSPHORUS_CONFIG = {"P_desired": 25, "P_fertilizer_content": 41}
POTASSIUM_CONFIG  = {"K_percent_desired": 3.0}

# Which CTC and K source to use from lab data
CTC_SOURCE = "ctc_ph7"      # "ctc_ph7" or "ctc_efetiva"
K_SOURCE   = "k_mg_dm3"     # "k_mg_dm3" (converts) or "k_cmolc_dm3" (direct)

# Phosphorus correction factor tables (clay % ranges → CT factor)
CT_TABLE_MEHLICH1 = {(0, 15): 1.0, (15, 35): 2.0, (35, 60): 3.0, (60, 100): 4.0}
CT_TABLE_RESIN    = {(0, 15): 0.8, (15, 35): 1.5, (35, 60): 2.5, (60, 100): 3.5}

# ══════════════════════════════════════════════════════════════════════════════
# SAMPLE LAB DATA (replace with your own CSV/Excel loader for production)
# ══════════════════════════════════════════════════════════════════════════════

ZONE_ID_MAP = {
    "XDSZT9": "Zone_A",
    "2gLKqM": "Zone_B",
    "XttU5o": "Zone_C",
    "G9mTYX": "Zone_D",
    "ADUTY4": "Zone_E",
}

LAB_ACIDEZ_CTC = {
    "S001": {"ph_h2o": 5.78, "ca_cmolc_dm3": 2.7, "mg_cmolc_dm3": 2.9, "ca_mg_ratio": 0.9,
             "al_cmolc_dm3": 0.0, "h_al_cmolc_dm3": 4.1, "ctc_efetiva_cmolc_dm3": 6.1,
             "sat_al_pct": 0.0, "sat_bases_pct": 59.1, "smp_index": 6.05},
    "S002": {"ph_h2o": 5.45, "ca_cmolc_dm3": 5.6, "mg_cmolc_dm3": 2.5, "ca_mg_ratio": 2.2,
             "al_cmolc_dm3": 0.2, "h_al_cmolc_dm3": 4.6, "ctc_efetiva_cmolc_dm3": 8.8,
             "sat_al_pct": 2.3, "sat_bases_pct": 65.0, "smp_index": 5.96},
    "S003": {"ph_h2o": 5.33, "ca_cmolc_dm3": 5.0, "mg_cmolc_dm3": 2.4, "ca_mg_ratio": 2.1,
             "al_cmolc_dm3": 0.2, "h_al_cmolc_dm3": 4.7, "ctc_efetiva_cmolc_dm3": 8.1,
             "sat_al_pct": 2.5, "sat_bases_pct": 62.7, "smp_index": 5.94},
    "S004": {"ph_h2o": 5.96, "ca_cmolc_dm3": 5.0, "mg_cmolc_dm3": 2.9, "ca_mg_ratio": 1.7,
             "al_cmolc_dm3": 0.0, "h_al_cmolc_dm3": 3.1, "ctc_efetiva_cmolc_dm3": 8.6,
             "sat_al_pct": 0.0, "sat_bases_pct": 73.1, "smp_index": 6.30},
    "S005": {"ph_h2o": 5.61, "ca_cmolc_dm3": 5.5, "mg_cmolc_dm3": 2.4, "ca_mg_ratio": 2.3,
             "al_cmolc_dm3": 0.0, "h_al_cmolc_dm3": 3.8, "ctc_efetiva_cmolc_dm3": 8.7,
             "sat_al_pct": 0.0, "sat_bases_pct": 69.1, "smp_index": 6.12},
}

LAB_MACRO = {
    "S001": {"om_pct": 3.6, "clay_pct": 54, "textura_class": 2,
             "s_mg_dm3": 17.0, "p_mehlich_mg_dm3": 18.5,
             "k_cmolc_dm3": 0.373, "ctc_ph7_cmolc_dm3": 10.1, "k_mg_dm3": 145.9},
    "S002": {"om_pct": 4.5, "clay_pct": 61, "textura_class": 1,
             "s_mg_dm3": 13.1, "p_mehlich_mg_dm3": 12.5,
             "k_cmolc_dm3": 0.479, "ctc_ph7_cmolc_dm3": 13.2, "k_mg_dm3": 187.4},
    "S003": {"om_pct": 4.3, "clay_pct": 58, "textura_class": 2,
             "s_mg_dm3": 9.4, "p_mehlich_mg_dm3": 10.6,
             "k_cmolc_dm3": 0.503, "ctc_ph7_cmolc_dm3": 12.6, "k_mg_dm3": 196.8},
    "S004": {"om_pct": 4.3, "clay_pct": 62, "textura_class": 1,
             "s_mg_dm3": 14.5, "p_mehlich_mg_dm3": 14.2,
             "k_cmolc_dm3": 0.575, "ctc_ph7_cmolc_dm3": 11.6, "k_mg_dm3": 225.0},
    "S005": {"om_pct": 5.0, "clay_pct": 61, "textura_class": 1,
             "s_mg_dm3": 21.1, "p_mehlich_mg_dm3": 14.2,
             "k_cmolc_dm3": 0.594, "ctc_ph7_cmolc_dm3": 12.3, "k_mg_dm3": 232.1},
}

LAB_MICRO = {
    "S001": {"cu_mg_dm3": 11.7, "zn_mg_dm3": 127.6, "b_mg_dm3": 0.26,
             "fe_mg_dm3": 6.282, "mn_mg_dm3": 17.2,
             "c_organico_pct": 2.03, "k_ctc_ratio": 3.693, "ca_ctc_ratio": 26.7,
             "mg_ctc_ratio": 28.7, "ca_mg_over_k_ratio": 15.0},
    "S002": {"cu_mg_dm3": 5.3, "zn_mg_dm3": 92.9, "b_mg_dm3": 0.27,
             "fe_mg_dm3": 3.524, "mn_mg_dm3": 21.4,
             "c_organico_pct": 2.54, "k_ctc_ratio": 3.629, "ca_ctc_ratio": 42.4,
             "mg_ctc_ratio": 18.9, "ca_mg_over_k_ratio": 16.9},
    "S003": {"cu_mg_dm3": 7.1, "zn_mg_dm3": 147.8, "b_mg_dm3": 0.28,
             "fe_mg_dm3": 5.545, "mn_mg_dm3": 35.3,
             "c_organico_pct": 2.43, "k_ctc_ratio": 3.992, "ca_ctc_ratio": 39.7,
             "mg_ctc_ratio": 19.0, "ca_mg_over_k_ratio": 14.7},
    "S004": {"cu_mg_dm3": 6.2, "zn_mg_dm3": 71.9, "b_mg_dm3": 0.29,
             "fe_mg_dm3": 3.540, "mn_mg_dm3": 11.8,
             "c_organico_pct": 2.43, "k_ctc_ratio": 4.957, "ca_ctc_ratio": 43.1,
             "mg_ctc_ratio": 25.0, "ca_mg_over_k_ratio": 13.7},
    "S005": {"cu_mg_dm3": 5.1, "zn_mg_dm3": 47.1, "b_mg_dm3": 0.29,
             "fe_mg_dm3": 3.885, "mn_mg_dm3": 14.9,
             "c_organico_pct": 2.83, "k_ctc_ratio": 4.829, "ca_ctc_ratio": 44.7,
             "mg_ctc_ratio": 19.5, "ca_mg_over_k_ratio": 13.3},
}

LAB_ZONES = {
    "S001": {"zone_name": "Zone_A", "area_ha": 2.3,
             **LAB_ACIDEZ_CTC["S001"], **LAB_MACRO["S001"], **LAB_MICRO["S001"]},
    "S002": {"zone_name": "Zone_B", "area_ha": 8.8,
             **LAB_ACIDEZ_CTC["S002"], **LAB_MACRO["S002"], **LAB_MICRO["S002"]},
    "S003": {"zone_name": "Zone_C", "area_ha": 2.3,
             **LAB_ACIDEZ_CTC["S003"], **LAB_MACRO["S003"], **LAB_MICRO["S003"]},
    "S004": {"zone_name": "Zone_D", "area_ha": 4.1,
             **LAB_ACIDEZ_CTC["S004"], **LAB_MACRO["S004"], **LAB_MICRO["S004"]},
    "S005": {"zone_name": "Zone_E", "area_ha": 4.7,
             **LAB_ACIDEZ_CTC["S005"], **LAB_MACRO["S005"], **LAB_MICRO["S005"]},
}

# ══════════════════════════════════════════════════════════════════════════════
# NUTRIENT MAP CONFIGURATION
# ══════════════════════════════════════════════════════════════════════════════
LAB_NUTRIENT_COLS = {
    "Calcium":            "ca_cmolc_dm3",
    "Magnesium":          "mg_cmolc_dm3",
    "Potassium":          "k_mg_dm3",
    "Sulfur":             "s_mg_dm3",
    "Organic Matter":     "om_pct",
    "Clay Content":       "clay_pct",
    "Phosphorus Mehlich": "p_mehlich_mg_dm3",
    "Base Saturation":    "sat_bases_pct",
    "Zinc":               "zn_mg_dm3",
    "Copper":             "cu_mg_dm3",
    "Boron":              "b_mg_dm3",
    "Iron":               "fe_mg_dm3",
    "Manganese":          "mn_mg_dm3",
}

LAB_NUTRIENT_UNITS = {
    "ca_cmolc_dm3":      "cmolc/dm\u00b3",
    "mg_cmolc_dm3":      "cmolc/dm\u00b3",
    "k_mg_dm3":          "mg/dm\u00b3",
    "s_mg_dm3":          "mg/dm\u00b3",
    "om_pct":            "%",
    "clay_pct":          "%",
    "p_mehlich_mg_dm3":  "mg/dm\u00b3",
    "sat_bases_pct":     "%",
    "zn_mg_dm3":         "mg/dm\u00b3",
    "cu_mg_dm3":         "mg/dm\u00b3",
    "b_mg_dm3":          "mg/dm\u00b3",
    "fe_mg_dm3":         "mg/dm\u00b3",
    "mn_mg_dm3":         "mg/dm\u00b3",
}

TITLE_TRANSLATIONS = {
    "Calcium": "Calcium (Ca)", "Magnesium": "Magnesium (Mg)",
    "Potassium": "Potassium (K)", "Sulfur": "Sulfur (S)",
    "Organic Matter": "Organic Matter", "Clay Content": "Clay Content",
    "Phosphorus Mehlich": "Phosphorus (Mehlich)",
    "Base Saturation": "Base Saturation (V%)",
    "Zinc": "Zinc (Zn)", "Copper": "Copper (Cu)", "Boron": "Boron (B)",
    "Iron": "Iron (Fe)", "Manganese": "Manganese (Mn)",
}

EQUATION_STRINGS = {
    "limestone_ca_mg_kg_ha":
        "Limestone = max(0, (4 - (Ca + Mg)) x 1000)  [kg/ha]",
    "limestone_base_sat_kg_ha":
        "Limestone = ((V2 - V1) x CTC / PRNT) x 100  [kg/ha]",
    "limestone_ca_sat_kg_ha":
        "Limestone = (Ca2 - Ca1) x 5.6 x CTC x (CaO/100) / (PRNT/100)  [kg/ha]",
    "gypsum_base_sat_v1_kg_ha":
        "Gypsum = 1000 x ((V2 - V1) x CTC / 50)  [kg/ha]",
    "gypsum_base_sat_v2_kg_ha":
        "Gypsum = 20 x (V2 - V1) x CTC  [kg/ha]",
    "gypsum_sulfur_kg_ha":
        "Gypsum = S_desired x Clay%  [kg/ha]",
    "gypsum_sulfur2_kg_ha":
        "Gypsum = max(0, 1000 x (0.6 x SumCations - Ca) x 6.4)  [kg/ha]",
    "phosphorus_kg_ha":
        "P2O5 = ((P_desired - P_current) x CT) / (fert% / 100)  [kg/ha]",
    "potassium_3pct_kg_ha":
        "K2O = (0.03 x CTC - K_cmol) x 942  [kg/ha]",
    "potassium_var_kg_ha":
        "K2O = (K%_desired/100 x CTC - K_cmol) x 1600  [kg/ha]",
}

# ══════════════════════════════════════════════════════════════════════════════
# 4. LOW-LEVEL HELPERS
# ══════════════════════════════════════════════════════════════════════════════
def _exists(path):
    return bool(path) and os.path.exists(path)


def _read_gdf(path, assume_crs="EPSG:4326", to_epsg=31982):
    if not _exists(path):
        return None
    gdf = gpd.read_file(path)
    if gdf.crs is None and assume_crs:
        gdf = gdf.set_crs(assume_crs)
    if to_epsg:
        gdf = gdf.to_crs(epsg=to_epsg)
    return gdf


def k_mg_to_cmol(k_mg):
    return np.nan if pd.isna(k_mg) else k_mg / 391.0


def get_ct_factor(clay_pct, method="Mehlich-1"):
    if pd.isna(clay_pct):
        return 3.0
    table = CT_TABLE_MEHLICH1 if method == "Mehlich-1" else CT_TABLE_RESIN
    for (lo, hi), ct in table.items():
        if lo <= clay_pct < hi:
            return ct
    return 3.0


def _get_zone_id(row, idx):
    sid = row.get("sample_id", None)
    if sid is None or pd.isna(sid) or str(sid).strip() == "":
        return f"Z{idx+1}"
    sid = str(sid).strip()
    return sid[:8] if len(sid) > 8 else sid


# ══════════════════════════════════════════════════════════════════════════════
# 5. AGRONOMIC EQUATION FUNCTIONS
# ══════════════════════════════════════════════════════════════════════════════
def _lime_ca_mg(Ca, Mg):
    if pd.isna(Ca) or pd.isna(Mg):
        return np.nan
    return max(0, (4 - (Ca + Mg)) * 1000)


def _lime_base_sat(V, V_des, CTC, PRNT):
    if pd.isna(V) or pd.isna(CTC):
        return np.nan
    if V >= V_des:
        return 0
    return ((V_des - V) * CTC / PRNT) * 100


def _lime_ca_sat(Ca_sat, Ca_des, CTC, CaO, PRNT):
    if pd.isna(Ca_sat) or pd.isna(CTC):
        return np.nan
    if Ca_sat >= Ca_des:
        return 0
    return (Ca_des - Ca_sat) * 5.6 * CTC * (CaO / 100) / (PRNT / 100)


def _gyp_base_sat_v1(V, V_t, CTC):
    if pd.isna(V) or pd.isna(CTC):
        return np.nan
    if V >= V_t:
        return 0
    return 1000 * ((V_t - V) * CTC / 50)


def _gyp_base_sat_v2(V, V_t, CTC):
    if pd.isna(V) or pd.isna(CTC):
        return np.nan
    if V >= V_t:
        return 0
    return 20 * (V_t - V) * CTC


def _gyp_sulfur(clay, S_des):
    if pd.isna(clay):
        return np.nan
    return S_des * clay


def _gyp_cation(Mg, Ca, K_cmol, Al):
    if any(pd.isna(x) for x in [Mg, Ca, K_cmol, Al]):
        return np.nan
    s = Mg + Ca + K_cmol + Al
    return max(0, 1000 * ((0.6 * s - Ca) * 6.4))


def _phosphorus(P, P_des, clay, fert, method):
    if pd.isna(P) or pd.isna(clay):
        return np.nan
    if P >= P_des:
        return 0
    CT = get_ct_factor(clay, method)
    return ((P_des - P) * CT) / (fert / 100)


def _k_3pct(K_cmol, CTC):
    if pd.isna(K_cmol) or pd.isna(CTC):
        return np.nan
    tgt = 0.03 * CTC
    if K_cmol >= tgt:
        return 0
    return (tgt - K_cmol) * 942


def _k_var(K_cmol, CTC, K_pct):
    if pd.isna(K_cmol) or pd.isna(CTC):
        return np.nan
    tgt = (K_pct / 100) * CTC
    if K_cmol >= tgt:
        return 0
    return (tgt - K_cmol) * 1600


# ══════════════════════════════════════════════════════════════════════════════
# 6. MAP DECORATOR FUNCTIONS
# ══════════════════════════════════════════════════════════════════════════════
def _title_bar(fig, title, subtitle=None):
    bar = fig.add_axes([0, 0.93, 1, 0.07])
    bar.set_xlim(0, 1); bar.set_ylim(0, 1)
    bar.add_patch(mpatches.FancyBboxPatch(
        (0, 0), 1, 1, boxstyle="square,pad=0", facecolor=PRIMARY,
        edgecolor="none", transform=bar.transAxes))
    bar.text(0.5, 0.58, title, ha="center", va="center", fontsize=15,
             fontweight="bold", color="white", transform=bar.transAxes)
    if subtitle:
        bar.text(0.5, 0.18, subtitle, ha="center", va="center", fontsize=9,
                 color=PALE, transform=bar.transAxes)
    bar.axis("off")


def _footer(fig, page_num, equation_text=None):
    ft = fig.add_axes([0, 0, 1, 0.06])
    ft.set_xlim(0, 1); ft.set_ylim(0, 1)
    ft.add_patch(mpatches.FancyBboxPatch(
        (0, 0), 1, 1, boxstyle="square,pad=0", facecolor=DARK,
        edgecolor="none", transform=ft.transAxes))
    if equation_text:
        ft.text(0.03, 0.50, f"Formula:  {equation_text}", ha="left", va="center",
                fontsize=7.5, color="white", fontstyle="italic", transform=ft.transAxes)
    ft.text(0.97, 0.50, f"Page {page_num}", ha="right", va="center",
            fontsize=9, fontweight="bold", color="white", transform=ft.transAxes)
    ft.axis("off")


def _add_logo(fig):
    if not _exists(LOGO_PATH):
        return
    try:
        import matplotlib.image as mpimg
        img = mpimg.imread(LOGO_PATH)
        ax_logo = fig.add_axes([0.02, 0.935, 0.12, 0.055])
        ax_logo.imshow(img, aspect="auto"); ax_logo.axis("off")
    except Exception:
        pass


def _north_arrow(fig):
    nax = fig.add_axes([0.06, 0.07, 0.05, 0.07])
    nax.axis("off")
    nax.annotate("", xy=(0.5, 0.75), xytext=(0.5, 0.15), xycoords="axes fraction",
                 arrowprops=dict(facecolor=PRIMARY, width=2.5, headwidth=9,
                                 edgecolor="white"))
    nax.text(0.5, 0.85, "N", ha="center", va="bottom", fontsize=10,
             fontweight="bold", color=PRIMARY, transform=nax.transAxes)


def _scale_bar(fig, ax):
    x0, x1 = ax.get_xlim()
    w = x1 - x0
    if w <= 0:
        return
    tgt = w / 5
    exp = int(np.floor(np.log10(tgt)))
    base = tgt / 10**exp
    nice = 1 if base < 2 else (2 if base < 5 else 5)
    length = nice * 10**exp
    label = f"{int(length)} m" if length < 1000 else f"{int(length/1000)} km"
    sb = fig.add_axes([0.30, 0.07, 0.25, 0.04])
    sb.axis("off")
    sb.hlines(0.30, 0.15, 0.85, colors=DARK, linewidth=2)
    sb.vlines([0.15, 0.85], 0.20, 0.40, colors=DARK, linewidth=2)
    sb.text(0.50, 0.05, label, ha="center", va="top", fontsize=8,
            color=DARK, fontweight="bold", transform=sb.transAxes)


def _summary_box(ax, lines, loc="upper left"):
    x, ha, va = (0.02, "left", "top") if "left" in loc else (0.98, "right", "top")
    y = 0.98 if "upper" in loc else 0.02
    txt = "\n".join(lines)
    ax.text(x, y, txt, transform=ax.transAxes, fontsize=9, fontweight="bold",
            va=va, ha=ha, family="monospace",
            bbox=dict(boxstyle="round,pad=0.5", facecolor="white",
                      alpha=0.92, edgecolor=PRIMARY, linewidth=1.5))


# ══════════════════════════════════════════════════════════════════════════════
# 7. CLASSIFICATION HELPERS
# ══════════════════════════════════════════════════════════════════════════════
def classify_nutrient(value, thresholds, labels):
    if pd.isna(value):
        return None
    vl, lo, md, gd = thresholds
    if value <= vl:
        return labels[0]
    elif value <= lo:
        return labels[1]
    elif value <= md:
        return labels[2]
    elif value <= gd:
        return labels[3]
    else:
        return labels[4]


# ══════════════════════════════════════════════════════════════════════════════
# 8. DATA LOADING — LAB DATA INJECTION
# ══════════════════════════════════════════════════════════════════════════════
def load_nutrition_data_from_lab():
    """
    Load management zones shapefile, inject lab data via zone_name join.
    Returns (merged_gdf, classification_scales_dict).
    """
    gdf = _read_gdf(AREAS_PATH, assume_crs="EPSG:4326", to_epsg=31982)
    if gdf is None:
        raise ValueError(f"Cannot read areas shapefile: {AREAS_PATH}")

    gdf["sample_id"] = gdf["sample_id"].astype(str).str.strip()
    gdf["zone_name"] = gdf["sample_id"].map(ZONE_ID_MAP)

    unmapped = gdf[gdf["zone_name"].isna()]["sample_id"].tolist()
    if unmapped:
        raise ValueError(
            f"Unmapped sample_id values: {unmapped}\n"
            f"Available ZONE_ID_MAP keys: {list(ZONE_ID_MAP.keys())}")

    df_lab = (pd.DataFrame.from_dict(LAB_ZONES, orient="index")
              .reset_index().rename(columns={"index": "lab_code"}))
    df_lab["lab_code"] = df_lab["lab_code"].astype(str)
    df_lab["zone_name"] = df_lab["zone_name"].astype(str)

    merged = gdf.merge(df_lab, on="zone_name", how="left", suffixes=("_gis", "_lab"))

    missing_lab = merged[merged["lab_code"].isna()]["sample_id"].tolist()
    if missing_lab:
        raise ValueError(f"Zones without lab data after merge: {missing_lab}")

    critical_cols = [
        "ca_cmolc_dm3", "mg_cmolc_dm3", "sat_bases_pct", "clay_pct",
        "p_mehlich_mg_dm3", "s_mg_dm3", "k_mg_dm3",
    ]
    ctc_col = "ctc_ph7_cmolc_dm3" if CTC_SOURCE == "ctc_ph7" else "ctc_efetiva_cmolc_dm3"
    critical_cols.append(ctc_col)

    missing_cols = [c for c in critical_cols if c not in merged.columns]
    if missing_cols:
        raise ValueError(f"Missing critical lab columns: {missing_cols}")

    for _, row in merged.iterrows():
        nulls = [c for c in critical_cols if pd.isna(row.get(c))]
        if nulls:
            raise ValueError(
                f"Zone {row['sample_id']} has null critical columns: {nulls}")

    merged["area_ha_gis"] = merged.geometry.area / 10000
    if "area_ha" not in merged.columns:
        merged["area_ha"] = merged["area_ha_gis"]

    merged = gpd.GeoDataFrame(merged, geometry="geometry", crs=gdf.crs)

    # Load classification scales from reference table (if available)
    scales = {}
    if _exists(NUTR_LIST_PATH):
        try:
            nut = pd.read_excel(NUTR_LIST_PATH)
            nut_max = nut[nut["Range"].str.upper() == "MAX"].copy()
            for _, row in nut_max.iterrows():
                level = str(row["Level"]).strip()
                unit = str(row["Unit"]).strip() if not pd.isna(row["Unit"]) else ""
                vl, lo, md, gd = (float(row["Very Low"]), float(row["Low"]),
                                   float(row["Medium"]), float(row["Good"]))
                scales[level] = {
                    "unit": unit,
                    "thresholds": [vl, lo, md, gd],
                    "labels": ["Very Low", "Low", "Medium", "Good", "High"],
                    "legend": [
                        f"<= {vl} {unit} | Very Low",
                        f"{vl} - {lo} {unit} | Low",
                        f"{lo} - {md} {unit} | Medium",
                        f"{md} - {gd} {unit} | Good",
                        f"> {gd} {unit} | High",
                    ],
                }
        except Exception as e:
            print(f"[WARN] Could not load classification scales: {e}. Using continuous maps.")

    return merged, scales


# ══════════════════════════════════════════════════════════════════════════════
# 9. MAP GENERATION FUNCTIONS
# ══════════════════════════════════════════════════════════════════════════════

# ---- 9a. Soil Collection Map ------------------------------------------------
def plot_soil_collection(areas_gdf, points_gdf, page_num):
    areas = areas_gdf.copy()
    if "area_ha" not in areas.columns:
        areas["area_ha"] = areas.geometry.area / 10000
    n = len(areas)
    colors = (ZONE_PALETTE * ((n // len(ZONE_PALETTE)) + 1))[:n]

    fig = plt.figure(figsize=A4_PORTRAIT)
    ax = fig.add_axes([0.05, 0.12, 0.90, 0.79])

    for i in range(n):
        areas.iloc[[i]].plot(ax=ax, facecolor=colors[i], edgecolor="white",
                             linewidth=1.8, alpha=0.80)
    areas.boundary.plot(ax=ax, edgecolor=DARK, linewidth=0.6, alpha=0.5)

    if points_gdf is not None and len(points_gdf):
        points_gdf.plot(ax=ax, color=PRIMARY, markersize=55, marker="o",
                        edgecolor="white", linewidth=2, zorder=5)
        for i, row in points_gdf.iterrows():
            ax.annotate(f"P{i+1}", xy=(row.geometry.x, row.geometry.y),
                        xytext=(7, 7), textcoords="offset points",
                        fontsize=7, fontweight="bold", color="white",
                        path_effects=[pe.withStroke(linewidth=2, foreground=PRIMARY)],
                        bbox=dict(boxstyle="round,pad=0.2", facecolor=PRIMARY,
                                  alpha=0.85, edgecolor="white"))

    for i, row in areas.iterrows():
        c = row.geometry.representative_point()
        zid = _get_zone_id(row, i)
        area_val = row.get("area_ha", row.geometry.area / 10000)
        ax.annotate(f"{zid}\n{area_val:.1f} ha", xy=(c.x, c.y),
                    ha="center", fontsize=7.5, fontweight="bold",
                    path_effects=[pe.withStroke(linewidth=3, foreground="white")],
                    bbox=dict(boxstyle="round,pad=0.3", facecolor="white",
                              alpha=0.92, edgecolor=DARK))
    ax.axis("off")

    total = areas["area_ha"].sum()
    n_pts = len(points_gdf) if points_gdf is not None else 0
    lines = ["SAMPLING SUMMARY", f"Zones:      {n}", f"Points:     {n_pts}",
             f"Total area: {total:.1f} ha"]
    if total > 0:
        lines.append(f"Density:    {n_pts/total:.2f} pts/ha")
    _summary_box(ax, lines)

    _title_bar(fig, "SOIL COLLECTION MAP", "Management zones and sampling points")
    _footer(fig, page_num)
    _north_arrow(fig); _scale_bar(fig, ax); _add_logo(fig)
    return fig


# ---- 9b. Nutrient Map (classified or continuous fallback) -------------------
def plot_nutrient(level_name, lab_col, merged, scales, page_num):
    if lab_col not in merged.columns or merged[lab_col].isna().all():
        return None

    has_scale = level_name in scales
    translated = TITLE_TRANSLATIONS.get(level_name, level_name)
    unit_label = LAB_NUTRIENT_UNITS.get(lab_col, "")

    fig = plt.figure(figsize=A4_PORTRAIT)
    ax = fig.add_axes([0.05, 0.12, 0.90, 0.79])
    data = merged.copy()

    if has_scale:
        spec = scales[level_name]
        data["class"] = data[lab_col].apply(
            lambda x: classify_nutrient(x, spec["thresholds"], spec["labels"]))
        data["class"] = pd.Categorical(data["class"], categories=spec["labels"],
                                        ordered=True)
        data.plot(column="class", cmap=NUTRITION_CMAP, edgecolor="white",
                  linewidth=1.2, legend=False, ax=ax)
    else:
        vmin, vmax = data[lab_col].min(), data[lab_col].max()
        if vmin == vmax:
            vmax = vmin + 1
        data.plot(column=lab_col, cmap=REPORT_CMAP, edgecolor="white",
                  linewidth=1.2, legend=False, ax=ax, vmin=vmin, vmax=vmax)
        sm = plt.cm.ScalarMappable(cmap=REPORT_CMAP,
                                    norm=plt.Normalize(vmin=vmin, vmax=vmax))
        sm.set_array([])
        cbar_ax = fig.add_axes([0.88, 0.25, 0.025, 0.45])
        cbar = fig.colorbar(sm, cax=cbar_ax)
        cbar.set_label(unit_label, fontsize=10, fontweight="bold", color=DARK)
        cbar.ax.tick_params(labelsize=8, colors=DARK)

    data.boundary.plot(ax=ax, edgecolor=DARK, linewidth=0.4, alpha=0.4)

    for i, r in data.iterrows():
        val = r.get(lab_col)
        c = r.geometry.representative_point()
        zid = _get_zone_id(r, i)
        if pd.notna(val):
            fmt = f"{val:.2f}" if abs(val) < 10 else f"{val:.1f}"
            ax.annotate(f"{zid}\n{fmt}", xy=(c.x, c.y), ha="center",
                        fontsize=7, fontweight="bold",
                        path_effects=[pe.withStroke(linewidth=2.5, foreground="white")],
                        bbox=dict(boxstyle="round,pad=0.2", facecolor="white",
                                  alpha=0.80, edgecolor=DARK, linewidth=0.5))
        else:
            ax.annotate(zid, xy=(c.x, c.y), ha="center", fontsize=6,
                        fontweight="bold", color=GRAY_DARK,
                        path_effects=[pe.withStroke(linewidth=2, foreground="white")])
    ax.axis("off")

    if has_scale:
        spec = scales[level_name]
        lg = fig.add_axes([0.62, 0.12, 0.34, 0.14])
        lg.axis("off")
        lg.add_patch(mpatches.FancyBboxPatch(
            (0, 0), 1, 1, boxstyle="round,pad=0.02", facecolor="white",
            edgecolor=PRIMARY, linewidth=1.5, transform=lg.transAxes))
        lg.text(0.5, 0.95, "LEGEND", ha="center", va="top", fontsize=8,
                fontweight="bold", color=PRIMARY, transform=lg.transAxes)
        for i, (clr, txt) in enumerate(zip(NUTRITION_COLORS, spec["legend"])):
            y = 0.80 - i * 0.15
            lg.add_patch(mpatches.Rectangle(
                (0.04, y - 0.04), 0.06, 0.08, facecolor=clr,
                edgecolor=DARK, lw=0.6, transform=lg.transAxes))
            lg.text(0.14, y, txt, ha="left", va="center", fontsize=7.5,
                    transform=lg.transAxes)

    subtitle = ("Classification by interpretation range" if has_scale
                else f"Continuous values ({unit_label})")
    _title_bar(fig, f"{translated.upper()} MAP", subtitle)
    _footer(fig, page_num)
    _north_arrow(fig); _scale_bar(fig, ax); _add_logo(fig)
    return fig


# ---- 9c. Recommendation Map ------------------------------------------------
def plot_recommendation(gdf, column, title, unit, equation_key, page_num):
    fig = plt.figure(figsize=A4_PORTRAIT)
    ax = fig.add_axes([0.05, 0.12, 0.88, 0.79])

    with_data    = gdf[gdf[column].notna() & (gdf[column] > 0)].copy()
    zero_data    = gdf[gdf[column].notna() & (gdf[column] == 0)].copy()
    missing_data = gdf[gdf[column].isna()].copy()

    if len(missing_data):
        missing_data.plot(ax=ax, facecolor="#F5F5F5", edgecolor=GRAY,
                          linewidth=0.8, linestyle="--", alpha=0.5)
    if len(zero_data):
        zero_data.plot(ax=ax, facecolor=GRAY, edgecolor="white",
                       linewidth=1.2, alpha=0.75)

    if len(with_data) == 0:
        gdf.plot(ax=ax, facecolor=GRAY, edgecolor="white", linewidth=1)
        ax.text(0.5, 0.5, "No recommendation needed\n(all values = 0 or missing)",
                ha="center", va="center", fontsize=13, color=DARK,
                transform=ax.transAxes,
                bbox=dict(boxstyle="round,pad=0.6", facecolor="white",
                          edgecolor=ACCENT))
    else:
        vmin, vmax = with_data[column].min(), with_data[column].max()
        if vmin == vmax:
            vmax = vmin + 1
        with_data.plot(column=column, cmap=REPORT_CMAP, edgecolor="white",
                       linewidth=1.3, legend=False, ax=ax, vmin=vmin, vmax=vmax)
        with_data.boundary.plot(ax=ax, edgecolor=DARK, linewidth=0.3, alpha=0.35)

        sm = plt.cm.ScalarMappable(cmap=REPORT_CMAP,
                                    norm=plt.Normalize(vmin=vmin, vmax=vmax))
        sm.set_array([])
        cbar_ax = fig.add_axes([0.88, 0.25, 0.025, 0.45])
        cbar = fig.colorbar(sm, cax=cbar_ax)
        cbar.set_label(unit, fontsize=10, fontweight="bold", color=DARK)
        cbar.ax.tick_params(labelsize=8, colors=DARK)

        for i, row in with_data.iterrows():
            c = row.geometry.representative_point()
            v = row[column]; a = row.get("area_ha", 0)
            zid = _get_zone_id(row, i)
            ax.annotate(f"{zid}\n{v:,.0f} {unit}\n({v*a:,.0f} kg)",
                        xy=(c.x, c.y), ha="center", va="center", fontsize=6.5,
                        fontweight="bold", color=DARK,
                        path_effects=[pe.withStroke(linewidth=3, foreground="white")],
                        bbox=dict(boxstyle="round,pad=0.25", facecolor="white",
                                  alpha=0.88, edgecolor=LIGHT, linewidth=0.8))

    for i, row in zero_data.iterrows():
        c = row.geometry.representative_point()
        zid = _get_zone_id(row, i)
        ax.annotate(f"{zid}\n0", xy=(c.x, c.y), ha="center", va="center",
                    fontsize=7, fontweight="bold", color="#2d8a4e",
                    path_effects=[pe.withStroke(linewidth=2, foreground="white")])

    for i, row in missing_data.iterrows():
        c = row.geometry.representative_point()
        zid = _get_zone_id(row, i)
        ax.annotate(zid, xy=(c.x, c.y), ha="center", va="center",
                    fontsize=6, color=GRAY_DARK, fontstyle="italic",
                    path_effects=[pe.withStroke(linewidth=1.5, foreground="white")])

    ax.axis("off")

    if len(with_data):
        total_kg = (with_data[column] * with_data["area_ha"]).sum()
        avg_rate = with_data[column].mean()
        area_app = with_data["area_ha"].sum()
        total_area = gdf["area_ha"].sum()
        _summary_box(ax, [
            "SUMMARY",
            f"Avg. rate:   {avg_rate:,.0f} {unit}",
            f"Total:       {total_kg/1000:,.1f} t",
            f"Applied to:  {area_app:.1f} ha",
            f"Total area:  {total_area:.1f} ha",
        ])

    legend_patches = []
    if len(zero_data):
        legend_patches.append(mpatches.Patch(
            facecolor=GRAY, edgecolor=DARK,
            label=f"No application needed ({len(zero_data)} zones)"))
    if len(missing_data):
        legend_patches.append(mpatches.Patch(
            facecolor="#F5F5F5", edgecolor=GRAY, linestyle="--",
            label=f"Missing data ({len(missing_data)} zones)"))
    if legend_patches:
        ax.legend(handles=legend_patches, loc="lower left", fontsize=8,
                  framealpha=0.92, edgecolor=PRIMARY)

    eq_str = EQUATION_STRINGS.get(equation_key, "")
    _title_bar(fig, title.upper())
    _footer(fig, page_num, equation_text=eq_str)
    _north_arrow(fig); _scale_bar(fig, ax); _add_logo(fig)
    return fig


# ---- 9d. Combined grid overview ---------------------------------------------
def plot_recommendations_grid(gdf, page_num):
    map_configs = [
        ("limestone_base_sat_kg_ha",  "Limestone (Base Sat.)",   "kg/ha"),
        ("limestone_ca_mg_kg_ha",     "Limestone (Ca+Mg)",       "kg/ha"),
        ("gypsum_base_sat_v1_kg_ha",  "Gypsum (Base Sat.)",      "kg/ha"),
        ("gypsum_sulfur_kg_ha",       "Gypsum (Sulfur)",         "kg/ha"),
        ("phosphorus_kg_ha",          "Phosphorus (P2O5)",       "kg/ha"),
        ("potassium_3pct_kg_ha",      "Potassium (K2O, 3%CTC)", "kg/ha"),
    ]
    valid = [(c, t, u) for c, t, u in map_configs
             if c in gdf.columns and gdf[c].notna().any()]
    if not valid:
        return None

    n = len(valid); nc = min(2, n); nr = (n + nc - 1) // nc
    fig, axes = plt.subplots(nr, nc, figsize=(8.27, 11.69))
    if n == 1:
        axes = [axes]
    elif nr == 1:
        axes = list(axes)
    else:
        axes = axes.flatten()

    for i, (col, title, unit) in enumerate(valid):
        ax = axes[i]
        pos = gdf[gdf[col].notna() & (gdf[col] > 0)].copy()
        zer = gdf[gdf[col].notna() & (gdf[col] == 0)].copy()
        if len(zer):
            zer.plot(ax=ax, facecolor=GRAY, edgecolor="white", linewidth=0.8)
        if len(pos) == 0:
            gdf.plot(ax=ax, facecolor=GRAY, edgecolor="white", linewidth=0.8)
            ax.text(0.5, 0.5, "—", ha="center", va="center", fontsize=12,
                    color=DARK, transform=ax.transAxes)
        else:
            vmin, vmax = pos[col].min(), pos[col].max()
            if vmin == vmax:
                vmax = vmin + 1
            pos.plot(column=col, cmap=REPORT_CMAP, edgecolor="white",
                     linewidth=0.9, legend=False, ax=ax, vmin=vmin, vmax=vmax)
            sm = plt.cm.ScalarMappable(cmap=REPORT_CMAP,
                                        norm=plt.Normalize(vmin=vmin, vmax=vmax))
            sm.set_array([])
            cbar = plt.colorbar(sm, ax=ax, shrink=0.55, aspect=15, pad=0.02)
            cbar.set_label(unit, fontsize=7)
            cbar.ax.tick_params(labelsize=6)
            for j_idx, row in pos.iterrows():
                c = row.geometry.representative_point()
                zid = _get_zone_id(row, j_idx)
                ax.annotate(f"{zid}\n{row[col]:,.0f}", xy=(c.x, c.y),
                            ha="center", fontsize=5.5, fontweight="bold",
                            path_effects=[pe.withStroke(linewidth=2,
                                                         foreground="white")])
            tot = (pos[col] * pos["area_ha"]).sum() / 1000
            ax.text(0.03, 0.97, f"Total: {tot:.1f} t", transform=ax.transAxes,
                    fontsize=7.5, fontweight="bold", va="top",
                    bbox=dict(facecolor="white", alpha=0.85,
                              edgecolor=PRIMARY, lw=0.8))
        for j_idx, row in zer.iterrows():
            c = row.geometry.representative_point()
            zid = _get_zone_id(row, j_idx)
            ax.annotate(f"{zid}\n0", xy=(c.x, c.y), ha="center", fontsize=5,
                        fontweight="bold", color="#2d8a4e",
                        path_effects=[pe.withStroke(linewidth=1.5,
                                                     foreground="white")])
        ax.set_title(title, fontsize=9, fontweight="bold", color=DARK, pad=4)
        ax.axis("off")

    for j in range(len(valid), len(axes)):
        axes[j].axis("off")

    fig.suptitle("RECOMMENDATIONS OVERVIEW", fontsize=14, fontweight="bold",
                 color=PRIMARY, y=0.98)
    fig.text(0.97, 0.01, f"Page {page_num}", ha="right", fontsize=9,
             fontweight="bold", color=DARK)
    plt.tight_layout(rect=[0, 0.02, 1, 0.96])
    return fig


# ══════════════════════════════════════════════════════════════════════════════
# 10. CALCULATE RECOMMENDATIONS
# ══════════════════════════════════════════════════════════════════════════════
def calculate_recommendations(merged):
    """Apply all agronomic fertilizer recommendation formulas."""
    if "ca_cmolc_dm3" not in merged.columns:
        raise ValueError(
            "Expected lab-native columns (ca_cmolc_dm3, etc.) in data. "
            f"Available: {merged.columns.tolist()}")

    ctc_col = ("ctc_ph7_cmolc_dm3" if CTC_SOURCE == "ctc_ph7"
               else "ctc_efetiva_cmolc_dm3")

    for idx, row in merged.iterrows():
        Ca   = row.get("ca_cmolc_dm3", np.nan)
        Mg   = row.get("mg_cmolc_dm3", np.nan)
        Al   = row.get("al_cmolc_dm3", np.nan)
        CTC  = row.get(ctc_col, np.nan)
        V    = row.get("sat_bases_pct", np.nan)
        Clay = row.get("clay_pct", np.nan)
        P    = row.get("p_mehlich_mg_dm3", np.nan)

        # Ca saturation % not reliably available — set NaN to avoid errors
        Ca_sat = np.nan

        if K_SOURCE == "k_cmolc_dm3":
            K_cmol = row.get("k_cmolc_dm3", np.nan)
        else:
            K_cmol = k_mg_to_cmol(row.get("k_mg_dm3", np.nan))

        # Limestone (3 methods)
        merged.loc[idx, "limestone_ca_mg_kg_ha"] = _lime_ca_mg(Ca, Mg)
        merged.loc[idx, "limestone_base_sat_kg_ha"] = _lime_base_sat(
            V, LIMESTONE_CONFIG["V_desired"], CTC, LIMESTONE_CONFIG["PRNT"])
        merged.loc[idx, "limestone_ca_sat_kg_ha"] = _lime_ca_sat(
            Ca_sat, LIMESTONE_CONFIG["Ca_sat_desired"], CTC,
            LIMESTONE_CONFIG["CaO_content"], LIMESTONE_CONFIG["PRNT"])

        # Gypsum (4 methods)
        merged.loc[idx, "gypsum_base_sat_v1_kg_ha"] = _gyp_base_sat_v1(
            V, GYPSUM_CONFIG["V_target"], CTC)
        merged.loc[idx, "gypsum_base_sat_v2_kg_ha"] = _gyp_base_sat_v2(
            V, GYPSUM_CONFIG["V_target"], CTC)
        merged.loc[idx, "gypsum_sulfur_kg_ha"] = _gyp_sulfur(
            Clay, GYPSUM_CONFIG["S_desired"])
        merged.loc[idx, "gypsum_sulfur2_kg_ha"] = _gyp_cation(Mg, Ca, K_cmol, Al)

        # Phosphorus
        merged.loc[idx, "phosphorus_kg_ha"] = _phosphorus(
            P, PHOSPHORUS_CONFIG["P_desired"], Clay,
            PHOSPHORUS_CONFIG["P_fertilizer_content"], P_EXTRACTION_METHOD)

        # Potassium (2 methods)
        merged.loc[idx, "potassium_3pct_kg_ha"] = _k_3pct(K_cmol, CTC)
        merged.loc[idx, "potassium_var_kg_ha"] = _k_var(
            K_cmol, CTC, POTASSIUM_CONFIG["K_percent_desired"])

    return merged


# ══════════════════════════════════════════════════════════════════════════════
# 11. MAIN REPORT PIPELINE
# ══════════════════════════════════════════════════════════════════════════════
def create_report():
    print("=" * 70)
    print("  SOIL NUTRITION REPORT — GENERATING")
    print("=" * 70)
    os.makedirs(os.path.dirname(OUTPUT_PDF), exist_ok=True)

    # Load spatial data
    areas_gdf  = _read_gdf(AREAS_PATH, assume_crs="EPSG:4326", to_epsg=31982)
    points_gdf = _read_gdf(POINTS_PATH, assume_crs="EPSG:4326", to_epsg=31982)

    # Load & merge nutrition data
    merged_nutrition, scales = load_nutrition_data_from_lab()

    # Sanity check
    print("\nMerged data sanity check:")
    sanity_cols = ["sample_id", "zone_name", "lab_code", "area_ha", "area_ha_gis",
                   "zn_mg_dm3", "p_mehlich_mg_dm3", "k_mg_dm3"]
    avail_sanity = [c for c in sanity_cols if c in merged_nutrition.columns]
    print(merged_nutrition[avail_sanity].to_string(index=False))

    # Area discrepancy warnings
    if "area_ha" in merged_nutrition.columns and "area_ha_gis" in merged_nutrition.columns:
        for _, row in merged_nutrition.iterrows():
            lab_a = row["area_ha"]
            gis_a = row["area_ha_gis"]
            if lab_a > 0 and abs(gis_a - lab_a) / lab_a > 0.10:
                print(f"  [WARN] Area discrepancy >10% for {row['sample_id']}: "
                      f"lab={lab_a:.2f} ha, GIS={gis_a:.2f} ha")

    # Compute recommendations
    merged_nutrition = calculate_recommendations(merged_nutrition)

    rec_cols = [c for c in merged_nutrition.columns if "kg_ha" in c]
    display_cols = ["sample_id", "zone_name", "area_ha"] + rec_cols
    avail = [c for c in display_cols if c in merged_nutrition.columns]
    print("\nRecommendation Summary:")
    print(merged_nutrition[avail].round(1).to_string(index=False))
    print()
    for col in rec_cols:
        if merged_nutrition[col].notna().any():
            t = (merged_nutrition[col].fillna(0) * merged_nutrition["area_ha"]).sum()
            a = merged_nutrition[col].mean()
            name = col.replace("_kg_ha", "").replace("_", " ").title()
            print(f"  {name:35s}: {t:>10,.0f} kg  ({t/1000:,.1f} t)  "
                  f"| Avg {a:,.0f} kg/ha")

    page_num = 1
    all_figs = []

    # Soil collection map
    if areas_gdf is not None and points_gdf is not None:
        fig = plot_soil_collection(areas_gdf, points_gdf, page_num)
        all_figs.append(fig); page_num += 1

    # Nutrient maps
    if merged_nutrition is not None:
        for lvl, lab_col in LAB_NUTRIENT_COLS.items():
            if lab_col not in merged_nutrition.columns:
                continue
            if merged_nutrition[lab_col].isna().all():
                continue
            fig = plot_nutrient(lvl, lab_col, merged_nutrition, scales, page_num)
            if fig:
                all_figs.append(fig); page_num += 1

    # Recommendation maps
    REC_MAP_CONFIGS = [
        ("limestone_base_sat_kg_ha",
         "Limestone Recommendation\n(Base Saturation Method)", "kg/ha"),
        ("limestone_ca_mg_kg_ha",
         "Limestone Recommendation\n(Ca + Mg Method)", "kg/ha"),
        ("limestone_ca_sat_kg_ha",
         "Limestone Recommendation\n(Ca Saturation in CTC)", "kg/ha"),
        ("gypsum_base_sat_v1_kg_ha",
         "Gypsum Recommendation\n(Base Saturation v1)", "kg/ha"),
        ("gypsum_sulfur_kg_ha",
         "Gypsum Recommendation\n(Sulfur x Clay Method)", "kg/ha"),
        ("gypsum_sulfur2_kg_ha",
         "Gypsum Recommendation\n(Cation Balance)", "kg/ha"),
        ("phosphorus_kg_ha",
         f"Phosphorus (P2O5) Recommendation\n({P_EXTRACTION_METHOD})", "kg/ha"),
        ("potassium_3pct_kg_ha",
         "Potassium (K2O) Recommendation\n(3% of CTC)", "kg/ha"),
        ("potassium_var_kg_ha",
         f"Potassium (K2O) Recommendation\n"
         f"({POTASSIUM_CONFIG['K_percent_desired']}% of CTC)", "kg/ha"),
    ]

    if merged_nutrition is not None:
        for col, title, unit in REC_MAP_CONFIGS:
            if col not in merged_nutrition.columns:
                continue
            if not merged_nutrition[col].notna().any():
                continue
            fig = plot_recommendation(merged_nutrition, col, title, unit,
                                      col, page_num)
            if fig:
                all_figs.append(fig); page_num += 1

        fig_grid = plot_recommendations_grid(merged_nutrition, page_num)
        if fig_grid:
            all_figs.append(fig_grid); page_num += 1

    # Save PDF
    print(f"\nSaving {len(all_figs)} pages to PDF...")
    with PdfPages(OUTPUT_PDF) as pdf:
        for fig in all_figs:
            pdf.savefig(fig, bbox_inches="tight")
            plt.close(fig)

    print(f"PDF saved: {OUTPUT_PDF}")
    print(f"Pages: {page_num - 1}")
    print("=" * 70)
    return merged_nutrition


# ══════════════════════════════════════════════════════════════════════════════
# RUN
# ══════════════════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    results = create_report()
