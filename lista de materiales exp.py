import streamlit as st
import pandas as pd
import io

st.title("💥 Explosión de BOM Recursiva con Detección de Ciclos")

st.write("Sube tu archivo **BOM en formato XLSX** y genera la explosión completa.")

# === Subir archivo ===
uploaded_file = st.file_uploader("📤 Cargar archivo BOM (.xlsx)", type=["xlsx"])

if uploaded_file is not None:

    # === Leer archivo BOM ===
    df = pd.read_excel(uploaded_file)

    # Normalizar nombres de columnas
    df.columns = [c.strip().upper() for c in df.columns]

    # === Construcción del diccionario BOM ===
    bom_dict = {}
    for _, row in df.iterrows():
        parent = str(row["SAP"])
        comp = str(row["CÓDIGO COMPONENTE"])
        desc = str(row["COMPONENTE"])
        qty = float(row["CANTIDAD"])
        rend = float(row["RENDIMIENTO"]) if not pd.isna(row["RENDIMIENTO"]) else 1
        bom_dict.setdefault(parent, []).append((comp, desc, qty, rend))

    # === DETECCIÓN DE CICLOS ===
    st.subheader("🔍 Detección de ciclos")

    ciclos_detectados = []
    for parent, components in bom_dict.items():
        for comp, desc, qty, rend in components:

            # Ciclo directo
            if comp == parent:
                ciclos_detectados.append(f"CICLO DIRECTO: {parent} → {comp}")

            # Ciclo indirecto corto (A → B → A)
            if comp in bom_dict:
                hijos_de_comp = [c[0] for c in bom_dict[comp]]
                if parent in hijos_de_comp:
                    ciclos_detectados.append(f"CICLO INDIRECTO: {parent} ↔ {comp}")

    if ciclos_detectados:
        st.error("⚠ Se detectaron ciclos en la BOM:")
        for c in ciclos_detectados:
            st.write("-", c)
    else:
        st.success("✔ No se detectaron ciclos en la BOM")

    # === Función recursiva para explotar ===
    def explode_bom(parent, factor=1):
        if parent not in bom_dict:
            return [(parent, "", factor)]
        results = []
        for comp, desc, qty, rend in bom_dict[parent]:
            new_factor = (qty * factor) / rend if rend != 0 else 0
            if comp in bom_dict:
                results.extend(explode_bom(comp, new_factor))
            else:
                results.append((comp, desc, new_factor))
        return results

    # === Explosión de todos los SAP raíz ===
    all_explosions = []

    for root in df["SAP"].astype(str).unique():
        root_info = df[df["SAP"].astype(str) == root].iloc[0]
        root_desc = root_info["DESCRIPCIÓN"]
        root_rend = root_info["RENDIMIENTO"]

        explosion = explode_bom(root, 1)
        df_explosion = pd.DataFrame(explosion, columns=["CODIGO_FINAL", "DESCRIPCION", "CANTIDAD_FINAL"])
        df_explosion = df_explosion.groupby(["CODIGO_FINAL", "DESCRIPCION"], as_index=False).sum()

        df_explosion.insert(0, "CODIGO_RAIZ", root)
        df_explosion.insert(1, "DESCRIPCION_RAIZ", root_desc)
        df_explosion.insert(2, "RENDIMIENTO_RAIZ", root_rend)

        all_explosions.append(df_explosion)

    df_all = pd.concat(all_explosions, ignore_index=True)

    st.subheader("📄 Vista previa de la explosión")
    st.dataframe(df_all.head(50))

    # === Exportar CSV ===
    csv_buffer = io.StringIO()
    df_all.to_csv(csv_buffer, index=False, encoding="utf-8-sig")
    csv_data = csv_buffer.getvalue()

    st.download_button(
        label="⬇ Descargar CSV con explosión completa",
        data=csv_data,
        file_name="explosion_todos.csv",
        mime="text/csv"
    )

