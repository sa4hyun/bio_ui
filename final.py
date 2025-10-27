import streamlit as st
import pandas as pd
import numpy as np
import math
import sys 

# -----------------------------------------------------
# 🚨 CONSTANTS DEFINITION: Based on 25 mm diameter
# -----------------------------------------------------

D_INITIAL_MM = 25.0
R_INITIAL_MM = D_INITIAL_MM / 2.0
A_INITIAL_MM2 = math.pi * (R_INITIAL_MM ** 2) # Initial Area (approx. 490.87 mm²)

# -----------------------------------------------------
# 🚨 CORE RESEARCH FUNCTIONS (Copper Cu2+ Ion)
# -----------------------------------------------------

def get_C_coefficients(T, Y_measured):
    """Calculates coefficients P, Q, R for the quadratic equation P*C^2 + Q*C + R = 0."""
    # Coefficients derived from the paper's formula (rearranged for C)
    P = (8.6259 * T**2) + (0.4502 * T) + 0.0051
    Q = (-11754 * T**2) + (613.04 * T) - 7.0304
    R = (3000000 * T**2) - (175842 * T) + 2151 - Y_measured
    return P, Q, R

def calculate_C(T, measured_Y):
    """Inversely calculates concentration (C) using the quadratic formula."""
    P, Q, R = get_C_coefficients(T, measured_Y)
    
    discriminant = Q**2 - 4 * P * R
    
    if P == 0 or discriminant < 0:
        return np.nan 

    C1 = (-Q + math.sqrt(discriminant)) / (2 * P)
    C2 = (-Q - math.sqrt(discriminant)) / (2 * P)
    
    # Select physically meaningful positive C value within the paper's range (50-1000 ppm)
    valid_C = [c for c in [C1, C2] if 50 <= c <= 1000]
    
    if valid_C:
        return min(valid_C)
    else:
        return np.nan

# -----------------------------------------------------
# UI SETUP
# -----------------------------------------------------
st.set_page_config(layout="wide")
st.title("Development of a Novel Eco-Friendly Heavy Metal Detection Method")
st.caption(f"Initial Diameter Standard: {D_INITIAL_MM} mm | Initial Area: {A_INITIAL_MM2:.3f} mm²")
st.markdown("---")


st.header("1. ImageJ Measurement Data and Conditions")

# -----------------------------------------------------
# INPUT SECTION
# -----------------------------------------------------

input_col1, input_col2 = st.columns(2)

with input_col1:
    st.subheader("① Required Experiment Conditions")
    
    # T input (Required for C inversion)
    T_for_C = st.number_input("Film Thickness T (mm):", key="t_for_c", value=0.015, format="%.3f", help="Assumed thickness of the film used in the experiment.")
    
    # T List input
    T_actual_text = st.text_area(
        "Actual Film Thickness T (mm) Data per Spot",
        key="t_actual_input",
        height=200,
        value="0.015\n0.016\n0.015\n0.014", 
        help="Input individual T values corresponding to the A_final order."
    )
    
    button_C = st.button("🔵 Start Heavy Metal Concentration C Estimation", key="btn_c", type="primary")


with input_col2:
    st.subheader("② ImageJ Final Area Input")
    
    final_area_text = st.text_area(
        "Hydrogel Final Area A_final (mm²) Data (Newline separated)",
        key="area_input",
        height=280,
        value="500.0\n515.5\n495.0\n510.5", 
        help="Paste the final measured area (mm²) for each hydrogel spot from ImageJ."
    )

st.markdown("---")


# -----------------------------------------------------
# ANALYSIS AND OUTPUT LOGIC
# -----------------------------------------------------

if button_C:
    try:
        # 1. Data Parsing and Validation
        final_areas = [float(x.strip()) for x in final_area_text.split('\n') if x.strip()]
        T_actuals = [float(x.strip()) for x in T_actual_text.split('\n') if x.strip()]
        
        if len(final_areas) != len(T_actuals):
            st.error("❌ Error: The number of Area data points must match the number of Thickness data points.")
            st.stop()
            
        if not final_areas:
            st.error("❌ Error: Data fields cannot be empty.")
            st.stop()
            
        results_df = pd.DataFrame({
            'Final_Area_A_final(mm²)' : final_areas,
            'Actual_Film_Thickness_T(mm)' : T_actuals
        })
        
        # Calculate Area Change Rate Y (%)
        results_df['Measured_Y(%)'] = ((results_df['Final_Area_A_final(mm²)'] - A_INITIAL_MM2) / A_INITIAL_MM2) * 100
        
        # 2. Individual C Inversion
        results_df['Inverted_C(ppm)'] = results_df.apply(
             lambda row: calculate_C(row['Actual_Film_Thickness_T(mm)'], row['Measured_Y(%)']), axis=1
        )
        
        # 3. Statistics (Internal calculation only)
        total_count = len(results_df)

        st.header("2. Analysis Results")
        
        st.subheader(f"✅ Result Summary: Concentration (C) Estimation based on Individual T")
        
        # 🚨 Average C and Std Dev (Metrics) are intentionally removed as requested

        st.warning("⚠️ This estimation is based on the paper's Copper (Cu²⁺) ion formula, and results are only valid within the 50–1000 ppm range.")
        
        st.markdown("---")

        # --- Individual Data List Output ---
        st.subheader("Individual Data Inversion Results")
        
        result_list_markdown = ""
        for i, row in results_df.iterrows():
            c_val = f"{row['Inverted_C(ppm)']:.3f} ppm" if not np.isnan(row['Inverted_C(ppm)']) else "Calculation Failed (Outside Valid Range)"
            y_val = f"{row['Measured_Y(%)']:.3f}%"
            
            result_list_markdown += (
                f"- **Data {i+1}**: "
                f"**Avg. Measured Y** ({y_val}), "
                f"**Inverted Concentration C** ({c_val})\n"
            )
        st.markdown(result_list_markdown)
        
        st.markdown("---")

        # --- Detailed DataFrame Output ---
        st.subheader("Detailed Measurement Table (Sorted by Y%)")
        
        results_df_sorted = results_df.sort_values(by='Measured_Y(%)', ascending=True).reset_index(drop=True)
        
        st.dataframe(results_df_sorted, use_container_width=True)


    except ValueError:
        st.error("Input Data Error: All data (Area and Thickness) must be numerical.")
    except Exception as e:
        st.error(f"Unexpected Processing Error: {e}")