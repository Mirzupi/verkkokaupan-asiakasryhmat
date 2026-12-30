# Kysy datalta

Kysy verkkokaupan myynnistä suomeksi. Tekoäly kirjoittaa SQL-kyselyn, tietokanta laskee vastauksen, ja kysely näytetään, jotta vastauksen voi tarkistaa.

Työn alla: tietokanta, tekoälyosa ja mittaus on tehty. Mittausta ei ole vielä ajettu oikealla tekoälyllä, ja käyttöliittymä puuttuu.

## Käyttö

    pip install -r requirements.txt
    python tietokanta/rakenna.py data/online_retail_II.xlsx data/myynti.duckdb
    ant auth login   # tai aseta ANTHROPIC_API_KEY; ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart
    python -m kysy "Paljonko myynti oli vuonna 2010?"
    python -m mittaus.mittaa --malli claude-haiku-5-5

Testit eivät käytä tekoälyä eivätkä maksa mitään: `pytest testit`

## Miten vastaukseen voi luottaa

- **Luvut tulevat tietokannasta.** Tekoäly ei näe tuloksia, vaan jättää lauseeseen paikan, johon ohjelma täyttää luvun.
- **Dataa ei voi muuttaa.** Tietokanta on avattu vain lukua varten, ja vain yksi SELECT-kysely kerrallaan sallitaan. Tiedostot ja verkko on estetty, ja kesto ja rivimäärä on rajattu.
- **Käsitteet on määritelty** tiedostossa [kysy/ohje.md](kysy/ohje.md). Myynti on myydyt tuotteet miinus peruutukset, ilman postikuluja.
- **Osumatarkkuus mitataan** 30 kysymyksellä, joiden oikeat vastaukset on laskettu erillisillä kyselyillä ([mittaus/kysymykset.py](mittaus/kysymykset.py)). Viidessä niistä oikea tulos on kieltäytyä tai kysyä tarkennusta.

## Rajoitukset

- Aineistossa ei ole maksutietoja, joten myynti on laskutettu summa, ei tilille tullut raha.
- Joulukuu 2011 on vajaa: aineisto päättyy 9.12.2011.
- Muutamalla rivillä on todennäköinen hintavirhe, esimerkiksi laskulla 556444 (38 970 puntaa). Niitä ei ole korjattu.

## Aineisto

Chen, D. (2012). Online Retail II. UCI Machine Learning Repository. https://doi.org/10.24432/C5CG6D (CC BY 4.0). Ohjelma lataa sen itse kansioon `data/` (noin 45 Mt). Aineistoa on muokattu: päällekkäiset rivit on poistettu ja rivit luokiteltu.
