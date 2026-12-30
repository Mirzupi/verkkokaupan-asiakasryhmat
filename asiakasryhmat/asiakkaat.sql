-- Yksi rivi per asiakas päivän $raja tietojen mukaan (raja itse ei ole mukana).
-- Summat ovat puntia. Peruutukset vähennetään, postikulut ovat pois ('muu').
WITH rajattu AS (
    SELECT * FROM rivit
    WHERE asiakas_id IS NOT NULL AND paiva < $raja
      AND rivityyppi IN ('myynti', 'peruutus')
      -- Lasku 556444: kirjausvirhe (60 x 649,50), joka on hyvitetty käsin rivillä,
      -- joka ei ole tuoterivi. Oikea osto on laskulla 556446.
      AND lasku_id <> '556444'
),
numeroitu AS (
    SELECT *, row_number() OVER (
        PARTITION BY asiakas_id, tuotekoodi, yksikkohinta, abs(maara), rivityyppi
        ORDER BY myyntiaika, rivi_id) AS nro
    FROM rajattu
),
-- Osto on peruttu kokonaan, jos samalle tuotteelle, hinnalle ja määrälle löytyy myöhempi peruutus.
voimassa AS (
    SELECT m.* FROM numeroitu m
    WHERE m.rivityyppi = 'myynti' AND NOT EXISTS (
        SELECT 1 FROM numeroitu p
        WHERE p.rivityyppi = 'peruutus' AND p.asiakas_id = m.asiakas_id
          AND p.tuotekoodi = m.tuotekoodi AND p.yksikkohinta = m.yksikkohinta
          AND p.maara = -m.maara AND p.nro = m.nro AND p.myyntiaika >= m.myyntiaika)
),
ostot AS (
    SELECT asiakas_id, count(DISTINCT paiva) AS ostopaivia,
           min(paiva) AS ensimmainen, max(paiva) AS viimeisin
    FROM voimassa GROUP BY asiakas_id
),
rahat AS (SELECT asiakas_id, sum(summa) AS myynti FROM rajattu GROUP BY asiakas_id)
SELECT o.asiakas_id, o.ostopaivia, CAST(r.myynti AS DOUBLE) AS myynti,
       date_diff('day', o.viimeisin, CAST($raja AS DATE)) AS paivia_viime_ostosta,
       date_diff('day', o.ensimmainen, CAST($raja AS DATE)) AS paivia_ensiostosta
FROM ostot o JOIN rahat r USING (asiakas_id)
WHERE r.myynti > 0
ORDER BY o.asiakas_id
