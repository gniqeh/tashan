# TASHAN 2026 PostgreSQL platvormi initsialiseerija kujunduse kirjeldus

Kirjutatud algusesse: see on PostgreSQL-i initsialiseerimise
juurutusskript. Ma ei ole professionaalne andmebaasiadministraator, vaid
järgisin nooti soovitust kasutada tuleviku baasina PG-andmebaasi, sest
tundub, et see on suhteliselt arenenud lahendus.

Tutvusin mõningate internetis leiduvate materjalidega ning koostasin
nende põhjal andmebaasi juurutusskripti. Käesolev README kirjeldab minu
loodud andmehalduse loogikat ja on ainult viitedokument. Kui mõni
lahendus ei ole mõistlik, võib seda muuta otse py-failis.

By beihe2

------------------------------------------------------------------------

# 1. Üldine ülesehitus

PG-andmebaasi üldine struktuur on:

andmebaas - äriruum - tabel - näidis/andmed

ehk neljatasandiline loogiline struktuur.

Äriandmed hallatakse ühtses `prod` andmebaasis. `prod` andmebaasi alla
on loodud 9 schema-t:

`sch1` kuni `sch9`.

Iga schema vastab ühele osakonnale. Iga osakond haldab enda andmeruumi.

Igal schema-l on 4 kasutajakontot. Näiteks `sch6` puhul:

-   `sch6s`
-   `sch6a`
-   `sch6b`
-   `sch6reader`

`sch6reader` on ainult andmete lugemiseks mõeldud konto, mida
kasutatakse näiteks väliste tööde või päringute jaoks.

`sch6s` on antud schema omanik (owner).

`sch6a` ja `sch6b` on tavakasutajad.

Nende õiguste erinevus on järgmine:

  ------------------------------------------------------------------------------------
  Õiguse kategooria  PostgreSQL     schXs          schXab            Selgitus
                     operatsioon                                     
  ------------------ -------------- -------------- ----------------- -----------------
  Schema kasutus     USAGE ON       ✅ Vaikimisi   ✅ Vaikimisi      Põhiline
                     SCHEMA         olemas         olemas            juurdepääs

  Andmete päring     SELECT         ✅ Vaikimisi   ✅ Vaikimisi      Äriandmete
                                    olemas         olemas            vaatamine

  Andmete lisamine   INSERT         ✅ Vaikimisi   ✅ Vaikimisi      Andmete
                                    olemas         olemas            sisestamine

  Andmete muutmine   UPDATE         ✅ Vaikimisi   ✅ Vaikimisi      Andmete hooldus
                                    olemas         olemas            

  Andmete            DELETE         ✅ Vaikimisi   ⚠️ Võimalik       Vaikimisi
  kustutamine                       olemas         eraldi anda       keelatud

  Tabelite loomine   CREATE TABLE   ✅ Vaikimisi   ⚠️ Võimalik       Väldib
                                    olemas         eraldi anda       andmestruktuuri
                                                                     segadust

  Tabelistruktuuri   ALTER TABLE    ✅ Vaikimisi   ❌                Mõjutab
  muutmine                          olemas         Põhimõtteliselt   andmemudeli
                                                   keelatud          stabiilsust

  Tabelite           DROP TABLE     ✅ Vaikimisi   ❌                Kõrge riskiga
  kustutamine                       olemas         Põhimõtteliselt   tegevus
                                                   keelatud          

  Vaadete loomine    CREATE VIEW    ✅ Vaikimisi   ⚠️ Vajadusel      Analüütilised
                                    olemas         võimalik anda     kasutused

  Funktsioonide      CREATE         ✅ Vaikimisi   ⚠️ Vajadusel      Täiustatud
  loomine            FUNCTION       olemas         võimalik anda     kasutused

  Õiguste jagamine   GRANT          ✅ Vaikimisi   ❌                Väldib õiguste
                                    olemas         Põhimõtteliselt   levikut
                                                   keelatud          
  ------------------------------------------------------------------------------------

------------------------------------------------------------------------

# 2. Kujunduse loogika

(1) Erinevate schema-de vahel kasutatakse õiguste eraldamist. Iga
    ärivaldkond vastutab enda andmeruumi eest, vältides teiste
    valdkondade andmete juhuslikku muutmist ja vähendades kasutusriske.

(2) Vajadusel võib lisada tavakasutajaid, kuid `schXs` tüüpi
    omanikkontosid ei tohiks piiramatult juurde luua. Kasutajakontod
    peaksid olema seotud ametikohtade, mitte konkreetsete inimestega.
    See on kujunduse oluline põhimõte.

Kui ametikohaga seotud kontot kasutatakse nõuetevastaselt, vastutab
vastav ametikoht vastavalt organisatsiooni sisekorrale.

(3) Lisasin eraldi `sdev` konto varuhaldurina.

Selle eesmärk:

(a) vältida olukorda, kus üksainus administraatorikonto muutub süsteemi
    hooldamisel kriitiliseks tõrkepunktiks;

(b) võimaldada paroolide taastamist ja administraatoriülesannete
    üleandmist.

```{=html}
<!-- -->
```
(4) Tehnoloogia ei saa asendada halduskorda. Tehnoloogia eesmärk on
    toetada ärikasutajaid ning vähendada tarbetuid piiranguid. Esmane
    õiguste kujundus peab olema mõistlik ja praktiline.

------------------------------------------------------------------------

# 3. Initsialiseerimise teostus

Eelkirjeldatud andmebaasi struktuur ja õiguste loogika realiseeritakse
Python programmiga.

Initsialiseerimise käigus kirjutatakse olemasolev `prod` andmebaas üle.
Enne käivitamist kuvatakse kasutajale hoiatus.

Kui skripti kasutatakse kontrollitud keskkonnas, ei tohiks tavapäraselt
tekkida juhuslikku kustutamisriski.

Skript loob pärast edukat käivitamist automaatselt kasutajakontode ja
paroolide nimekirja.

See fail sisaldab kõiki initsialiseeritud kontosid ja nende paroole ning
administraator peab seda hoolikalt säilitama.

Kindlasti ei tohiks seda faili jätta serverisse avalikult
kättesaadavasse kohta.
