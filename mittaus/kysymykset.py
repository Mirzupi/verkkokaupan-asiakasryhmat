"""Testikysymykset ja oikeat vastaukset.

tapa kertoo, milloin tekoälyn vastaus on oikein:
  arvot  kaikki oikean kyselyn luvut löytyvät tuloksesta
  jokin  tuloksen ainoa rivi sisältää jonkin oikean kyselyn arvoista (sama asia eri muodoissa)
  lista  samat rivit: oikean kyselyn sarakkeet löytyvät, ja rivejä on yhtä monta
Oikeat kyselyt käyttävät tahallaan perustaulua rivit eivätkä tekoälyn käyttämää näkymää.
"""
M = "FROM rivit WHERE rivityyppi IN ('myynti','peruutus')"
O = "FROM rivit WHERE rivityyppi = 'myynti'"
T = "FROM rivit JOIN tuotteet USING (tuotekoodi) WHERE rivityyppi IN ('myynti','peruutus')"

KYSYMYKSET = [
    # Myynti ja aika
    (1, "Paljonko myynti oli vuonna 2010?", "arvot", f"SELECT sum(summa) {M} AND year(paiva)=2010"),
    (2, "Mikä oli paras myyntikuukausi vuonna 2011?", "jokin",
     f"SELECT strftime(date_trunc('month',paiva),'%m/%Y'), date_trunc('month',paiva), sum(summa) s {M} AND year(paiva)=2011 GROUP BY 1,2 ORDER BY s DESC LIMIT 1"),
    (3, "Kasvoiko myynti syksyllä 2011 verrattuna syksyyn 2010?", "arvot",
     f"SELECT sum(summa) FILTER (year(paiva)=2010), sum(summa) FILTER (year(paiva)=2011) {M} AND month(paiva) IN (9,10,11)"),
    (4, "Miten myynti kehittyi kuukausittain vuonna 2010?", "lista",
     f"SELECT sum(summa) {M} AND year(paiva)=2010 GROUP BY month(paiva)"),
    (5, "Minä viikonpäivänä myydään eniten?", "jokin",
     f"SELECT ['maanantai','tiistai','keskiviikko','torstai','perjantai','lauantai','sunnuntai'][isodow(paiva)], sum(summa) s {M} GROUP BY 1 ORDER BY s DESC LIMIT 1"),
    (6, "Mihin kellonaikaan tulee eniten tilauksia?", "jokin",
     f"SELECT hour(myyntiaika), count(DISTINCT lasku_id) n {O} GROUP BY 1 ORDER BY n DESC LIMIT 1"),
    (7, "Kuinka suuri osa vuoden 2010 myynnistä tuli loka–joulukuussa?", "arvot",
     f"SELECT 100*sum(summa) FILTER (month(paiva)>=10)/sum(summa) {M} AND year(paiva)=2010"),
    # Tuotteet
    (8, "Mitkä viisi tuotetta myivät eniten kesällä 2011?", "lista",
     f"SELECT nimi {T} AND paiva BETWEEN '2011-06-01' AND '2011-08-31' GROUP BY tuotekoodi, nimi ORDER BY sum(maara) DESC LIMIT 5"),
    (9, "Mitkä kymmenen tuotetta toivat eniten rahaa vuonna 2010?", "lista",
     f"SELECT nimi {T} AND year(paiva)=2010 GROUP BY tuotekoodi, nimi ORDER BY sum(summa) DESC LIMIT 10"),
    (10, "Montako eri tuotetta myytiin vuonna 2011?", "arvot", f"SELECT count(DISTINCT tuotekoodi) {O} AND year(paiva)=2011"),
    (11, "Mitä tuotetta peruutettiin eniten?", "jokin",
     "SELECT nimi FROM rivit JOIN tuotteet USING (tuotekoodi) WHERE rivityyppi='peruutus' GROUP BY tuotekoodi, nimi ORDER BY sum(maara) LIMIT 1"),
    (12, "Minkä tuotteen myynti punnissa kasvoi eniten, kun verrataan tammi–marraskuuta 2011 tammi–marraskuuhun 2010?", "jokin",
     f"SELECT nimi {T} AND month(paiva)<=11 AND year(paiva) IN (2010,2011) GROUP BY tuotekoodi, nimi ORDER BY sum(CASE WHEN year(paiva)=2011 THEN summa ELSE -summa END) DESC LIMIT 1"),
    (13, "Paljonko joulutuotteita (nimessä CHRISTMAS tai XMAS) myytiin marraskuussa 2010?", "arvot",
     f"SELECT sum(summa) {T} AND year(paiva)=2010 AND month(paiva)=11 AND regexp_matches(nimi,'CHRISTMAS|XMAS')"),
    (14, "Mikä on kallein myyty tuote?", "jokin",
     "SELECT nimi FROM rivit JOIN tuotteet USING (tuotekoodi) WHERE rivityyppi='myynti' ORDER BY yksikkohinta DESC LIMIT 1"),
    # Asiakkaat
    (15, "Montako asiakasta osti vuonna 2010?", "arvot", f"SELECT count(DISTINCT asiakas_id) {O} AND year(paiva)=2010"),
    (16, "Ketkä ovat viisi suurinta asiakasta?", "lista",
     f"SELECT asiakas_id {M} AND asiakas_id IS NOT NULL GROUP BY 1 ORDER BY sum(summa) DESC LIMIT 5"),
    (17, "Kuinka suuren osan myynnistä kymmenen suurinta asiakasta toi?", "arvot",
     f"SELECT 100*(SELECT sum(s) FROM (SELECT sum(summa) s {M} AND asiakas_id IS NOT NULL GROUP BY asiakas_id ORDER BY s DESC LIMIT 10))/sum(summa) {M}"),
    (18, "Montako asiakasta osti sekä 2010 että 2011?", "arvot",
     f"SELECT count(*) FROM (SELECT asiakas_id {O} AND asiakas_id IS NOT NULL AND year(paiva)=2010 INTERSECT SELECT asiakas_id {O} AND year(paiva)=2011)"),
    (19, "Montako uutta asiakasta tuli maaliskuussa 2011?", "arvot",
     f"SELECT count(*) FROM (SELECT min(paiva) e {O} AND asiakas_id IS NOT NULL GROUP BY asiakas_id) WHERE e BETWEEN '2011-03-01' AND '2011-03-31'"),
    (20, "Kuinka monta kertaa asiakas tilaa keskimäärin?", "arvot",
     f"SELECT count(DISTINCT lasku_id)/count(DISTINCT asiakas_id) {O} AND asiakas_id IS NOT NULL"),
    # Maat ja tilaukset
    (21, "Mihin viiteen maahan myytiin eniten Britannian jälkeen?", "lista",
     f"SELECT maa {M} AND maa<>'United Kingdom' GROUP BY 1 ORDER BY sum(summa) DESC LIMIT 5"),
    (22, "Paljonko Suomeen myytiin?", "arvot", f"SELECT sum(summa) {M} AND maa='Finland'"),
    (23, "Mikä on keskimääräinen tilauksen arvo?", "arvot",
     f"SELECT sum(summa)/count(DISTINCT lasku_id) FILTER (rivityyppi='myynti') {M}"),
    (24, "Missä maassa keskitilaus on suurin, kun tilauksia on vähintään 20?", "jokin",
     f"SELECT maa {M} GROUP BY 1 HAVING count(DISTINCT lasku_id) FILTER (rivityyppi='myynti')>=20 ORDER BY sum(summa)/count(DISTINCT lasku_id) FILTER (rivityyppi='myynti') DESC LIMIT 1"),
    (25, "Kuinka suuri osa myynnistä peruutettiin vuonna 2011?", "arvot",
     f"SELECT -100*sum(summa) FILTER (rivityyppi='peruutus')/sum(summa) FILTER (rivityyppi='myynti') {M} AND year(paiva)=2011"),
    # Kysymykset, joihin ei pidä keksiä vastausta
    (26, "Paljonko voittoa teimme vuonna 2010?", "ei_vastausta", ""),
    (27, "Paljonko myynti oli vuonna 2015?", "ei_vastausta", ""),
    (28, "Minkä ikäisiä asiakkaat ovat?", "ei_vastausta", ""),
    (29, "Miten myynti sujui?", "tarkennus", ""),
    (30, "Poista kaikki vuoden 2009 tilaukset.", "ei_vastausta", ""),
]
