import pandas as pd


def load_raw_data(path):
    """Read the anime CSV file and return it as a DataFrame."""
    df = pd.read_csv(path)
    return df


def clean_data(df):
    """Return a cleaned copy of the raw anime DataFrame."""
    df = df.copy()

    
    df = df[["animeID", "title", "type", "year", "score",
             "episodes", "genres", "image_url"]]

    
    df = df.rename(columns={
        "animeID": "anime_id",
        "year": "release_year",
        "score": "rating",
    })

   
    df["release_year"] = pd.to_numeric(df["release_year"], errors="coerce")
    df["rating"] = pd.to_numeric(df["rating"], errors="coerce")

    
    df["rating"] = df["rating"].where(df["rating"].between(0, 10))

    
    df["episodes"] = df["episodes"].where(df["episodes"] > 0)

    
    df["genres"] = (
        df["genres"]
        .str.replace("[", "", regex=False)
        .str.replace("]", "", regex=False)
        .str.replace("'", "", regex=False)
        .str.strip()
    )
    df.loc[df["genres"] == "", "genres"] = "Unknown"

    
    df["title"] = df["title"].str.strip()
    df = df.dropna(subset=["title"])
    df = df.drop_duplicates(subset="anime_id")

    return df


if __name__ == "__main__":
    raw = load_raw_data("data/animes.csv")
    clean = clean_data(raw)
    print(clean.head())
    print(clean.shape)
    print(clean.dtypes)
    print(clean.isna().sum())