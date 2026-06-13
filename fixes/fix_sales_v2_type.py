import pandas as pd

def repair_dataframe(df):

    # Fix: 'age' expected int64 but contains non-numeric values
    # pd.to_numeric with errors='coerce' converts bad values to NaN, then fill with 0
    df['age'] = pd.to_numeric(df['age'], errors='coerce').fillna(0).astype(int)

    return df

if __name__ == "__main__":
    df = pd.read_csv(r"data/broken/sales_v2_type.csv")
    df = repair_dataframe(df)
    df.to_csv(r"data/fixed/sales_v2_type_repaired.csv", index=False)
    print("Fix applied. Saved to data/fixed/sales_v2_type_repaired.csv")
