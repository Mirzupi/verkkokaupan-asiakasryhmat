# Kysy datalta

Sovellus, jolta voi kysyä verkkokaupan myynnistä suomeksi. Työn alla: tietokanta on valmis, kysymysosa tulossa.

    pip install -r requirements.txt
    python tietokanta/rakenna.py data/online_retail_II.xlsx data/myynti.duckdb
    pytest testit

Aineisto: Chen, D. (2012). Online Retail II. UCI Machine Learning Repository. https://doi.org/10.24432/C5CG6D (CC BY 4.0). Ohjelma lataa sen itse kansioon `data/` (noin 45 Mt). Aineisto on muokattu: päällekkäiset rivit on poistettu ja rivit luokiteltu.

## Asiakasryhmittely

Verkkokaupan asiakkaat jaetaan viiteen ryhmään sen mukaan, milloin, kuinka usein ja kuinka paljon he ovat ostaneet (k-means). Käyttää samaa tietokantaa, ei maksullisia palveluja.

    python asiakasryhmat/ryhmittele.py data/myynti.duckdb tulokset
