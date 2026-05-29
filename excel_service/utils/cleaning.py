import pandas as pd
import re

# -----------------------------
# BASIC TEXT CLEANING
# -----------------------------
def remove_non_printing(df):
    return df.applymap(
        lambda x: re.sub(r"[\x00-\x1F\x7F-\x9F]", "", x) if isinstance(x, str) else x
    )

def trim_spaces(df):
    def clean(x):
        if isinstance(x, str):
            # Replace all whitespace types with a single normal space
            x = re.sub(r"\s+", " ", x)

            # Remove leading/trailing spaces
            x = x.strip()

            # Remove non-breaking spaces
            x = x.replace("\u00A0", "")

            return x
        return x

    return df.applymap(clean)

def normalize_numeric_spacing(df):
    for col in df.columns:
        if df[col].dtype == "object":
            df[col] = df[col].str.replace(r"\s+", "", regex=True)
    return df


def capitalise_first_letter(df):
    for col in df.select_dtypes(include=["object"]).columns:
        df[col] = df[col].str.strip().str.capitalize()
    return df

# -----------------------------
# DATE DETECTION + NORMALIZATION
# -----------------------------
def detect_dates(df, parse_threshold: float = 0.6):
    """Detect and normalize multiple date formats.

    - For object columns, attempt pd.to_datetime(..., errors="coerce") without forcing a single format.
    - If parse success rate >= parse_threshold, treat the column as date.
    - The dashboard/export will handle ISO normalization.
    """
    for col in df.columns:
        if df[col].dtype != "object":
            continue

        s = df[col]
        try:
            converted = pd.to_datetime(s, errors="coerce")
            parse_success_rate = float(converted.notna().mean()) if len(s) else 0.0
            if parse_success_rate >= parse_threshold:
                df[col] = converted
        except Exception:
            pass

    return df


def convert_numeric_strings(df):
    for col in df.columns:
        if df[col].dtype == "object":
            df[col] = (
                df[col]
                .astype(str)
                .str.replace(",", "", regex=False)
                .str.strip()
            )
            df[col] = pd.to_numeric(df[col], errors="ignore")
    return df


# -----------------------------
# NUMERIC CONVERSION (SAFE)
# -----------------------------
def enforce_column_types(df):
    for col in df.columns:
        # Do NOT convert datetime columns
        if pd.api.types.is_datetime64_any_dtype(df[col]):
            continue

        # Convert only non-date columns
        try:
            df[col] = pd.to_numeric(df[col], errors="ignore")
        except Exception:
            pass

    return df

# -----------------------------
# HEADER FIX
# -----------------------------
def promote_first_row_to_header(df):
    first_row = df.iloc[0]
    if all(isinstance(x, str) for x in first_row):
        df.columns = first_row
        df = df[1:].reset_index(drop=True)
    return df

# -----------------------------
# DUPLICATES & EMPTY ROWS
# -----------------------------
def remove_duplicates(df):
    return df.drop_duplicates().reset_index(drop=True)

def remove_empty_rows(df):
    return df.dropna(how="all").reset_index(drop=True)

# -----------------------------
# COLUMN NAME NORMALIZATION
# -----------------------------
def normalize_column_names(df):
    df.columns = (
        df.columns
        .str.strip()
        .str.lower()
        .str.replace(" ", "_")
        .str.replace(r"[^a-zA-Z0-9_]", "", regex=True)
    )
    return df

def convert_text_numbers(df):
    for col in df.columns:
        df[col] = pd.to_numeric(df[col], errors="ignore")
    return df

def fix_inconsistent_capitalization(df):
    for col in df.columns:
        if df[col].dtype == "object":
            df[col] = df[col].astype(str).str.strip().str.capitalize()
    return df


def find_duplicates(df):
    """Return duplicate rows (excluding the first occurrence)."""
    dup = df[df.duplicated(keep="first")]
    return dup.reset_index(drop=True)

# -----------------------------
# MAIN CLEANING PIPELINE
# -----------------------------
def clean_dataframe(df):
    df = promote_first_row_to_header(df)
    df = remove_non_printing(df)
    df = trim_spaces(df)
    df = capitalise_first_letter(df)
    df = convert_numeric_strings(df)

    df = remove_empty_rows(df)
    df = remove_duplicates(df)

    # Detect dates BEFORE numeric conversion
    df = detect_dates(df)

    # Convert numbers WITHOUT touching dates
    df = enforce_column_types(df)

    # Final dedupe
    df = df.drop_duplicates().reset_index(drop=True)

    return df


