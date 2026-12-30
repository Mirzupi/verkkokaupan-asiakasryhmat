# Verkkokaupan asiakasryhmät ja ostopolut

Koneoppimismalli jakaa verkkokaupan 5 832 asiakasta viiteen ryhmään ostokäyttäytymisen perusteella.
Tuloksista on tehty jokaiselle ryhmälle oma ostopolku.

**Katso työnäyte:** https://mirzupi.github.io/ostopolut.html

![Viisi asiakasryhmää: 8 % asiakkaista tuo 56 % myynnistä](kuvat/asiakasryhmat.png)

## Tulokset

| Ryhmä | Asiakkaista | Myynnistä | Osti uudelleen* | Tuttuja tuotteita** |
|---|---|---|---|---|
| Avainasiakkaat | 8 % | 56 % | 96 % | 55 % |
| Vakioasiakkaat | 22 % | 25 % | 80 % | 41 % |
| Uudet ja satunnaiset | 19 % | 4 % | 68 % | 30 % |
| Hiljenneet | 23 % | 12 % | 45 % | 24 % |
| Kerran käyneet | 28 % | 3 % | 25 % | 16 % |

\* Ryhmät tehtiin 9.6.2011 asti kertyneillä tiedoilla, ja sen jälkeen katsottiin, kuka osti seuraavan puolen vuoden aikana.
\** Ennestään tuttujen tuotteiden osuus tilausriveistä niillä, jotka ostivat testijaksolla uudelleen.

## Näin se toimii

1. **Tietokanta** (`tietokanta/rakenna.py`): lataa aineiston, poistaa päällekkäiset rivit ja erottaa myynnin, peruutukset ja postikulut.
2. **Asiakastiedot** (`asiakasryhmat/asiakkaat.sql`): laskee jokaiselle asiakkaalle kolme mittaa: milloin hän osti viimeksi, kuinka monena päivänä hän on ostanut ja kuinka paljon.
3. **Ryhmittely** (`asiakasryhmat/ryhmittele.py`): tasaa mitat logaritmilla ja skaalauksella ja etsii ryhmät k-means-menetelmällä. Tekee myös testin tulevilla ostoilla ja kaavion.
4. **Ostopolku** (`asiakasryhmat/ostopolku.py`): laskee, kuinka nopeasti eri ryhmät ostavat uudelleen ja kuinka usein ne valitsevat tuttuja tuotteita.

### Miksi viisi ryhmää

Ryhmien määrää 2–8 verrattiin selkeyden (siluetti) ja pysyvyyden (satunnaisotokset) avulla. Selkein jako olisi ollut kaksi ryhmää, mutta se on liian karkea palvelun suunnitteluun. Viisi ryhmää pysyi lähes samana otoksesta toiseen (0,90, kun 1 on täysin sama). Seitsemällä ryhmällä pysyvyys laski arvoon 0,80.

## Rajoitukset

- Noin 14 % myynnistä on ilman asiakasnumeroa eikä ole mukana. Osuudet koskevat siis tunnistettujen asiakkaiden ostoja.
- Ryhmien rajat eivät ole jyrkkiä: viiden ryhmän siluetti on 0,34.
- Aineisto on vuosilta 2009–2011, ja monet asiakkaista ovat tukkureita. Tulokset eivät sellaisenaan päde kuluttajakauppaan.
- Aineistosta ei näe, mistä asiakas tuli, mitä hän selaili tai miksi hän lopetti ostamisen.

## Kokeile itse

    pip install -r requirements.txt
    python tietokanta/rakenna.py data/online_retail_II.xlsx data/myynti.duckdb
    python asiakasryhmat/ryhmittele.py data/myynti.duckdb tulokset
    python asiakasryhmat/ostopolku.py data/myynti.duckdb
    python -m pytest testit

Tietokannan rakentaminen lataa samalla aineiston (noin 45 Mt).

## Oma osuuteni

Valitsin aiheen ja näkökulman. Toteutuksessa käytin Claude Codea.

## Aineisto

Chen, D. (2012). *Online Retail II*. UCI Machine Learning Repository. https://doi.org/10.24432/C5CG6D. Lisenssi [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.fi). Aineistoa on muokattu: päällekkäiset rivit on poistettu ja rivit luokiteltu. Asiakkaat näkyvät aineistossa vain numeroina.
