# camera-map

Karta över **publikt dokumenterade kameror på Åland**.

This repository maps **publicly documented cameras on Åland** — live webcams, official traffic cameras, crowd-mapped CCTV, and government cameras described in public sources.

![Karta över dokumenterade kameror på Åland](docs/aland-cameras-map.png)

Bara de kameror som har en publik bild (övriga med plats syns på kartan när filtret *Endast publik bild* är av):

![Karta över kameror med publik bild](docs/publika-bildkameror-karta.png)

Så här ser flödena ut (hämtade 2026-08-13):

![Stillbilder från de publika kamerorna](docs/publika-bildkameror.png)

## Vad som finns / What’s here

| Fil | Innehåll |
| --- | --- |
| `index.html` | Interaktiv karta (Leaflet) |
| `overview.html` | Översiktsvy för bild (hela Åland + Mariehamn). `?only=public` visar bara kameror med publik bild |
| `docs/aland-cameras-map.png` | Statisk karta, alla punkter |
| `docs/publika-bildkameror-karta.png` | Statisk karta, bara kameror med publik bild |
| `docs/publika-bildkameror.png` | Kontaktkarta med aktuella stillbilder |
| `docs/mariehamn-flodesmatare-karta-2025.pdf` | Officiell karta över Mariehamns sex flödesmätare |
| `data/aland-cameras.geojson` | Snapshot 2026-08-13, kameror med känd plats |
| `data/aland-cameras-unlocated.json` | Dokumenterade kameror utan publicerad plats |
| `_headers` | Cache- och content-type-regler för Cloudflare Pages |
| `wrangler.toml` | Pages-projekt, ingen build och ingen backend |
| `package.json` | Bara skript. Inga beroenden, `npm run build` gör ingenting |

Öppna kartan med en lokal server, till exempel:

```bash
python3 -m http.server 8080
```

Sedan [http://localhost:8080](http://localhost:8080). `file://` fungerar inte eftersom kartan hämtar GeoJSON via `fetch`.

## Klicka fram bilden

Klicka en markör för popup med stillbild. Klicka bilden så öppnas den i full storlek, med knapp för att hämta om och en automatisk uppdatering var tjugonde sekund så länge rutan är öppen. Esc eller klick utanför stänger.

Kameror utan direktlänkad fil visar i stället vad som faktiskt finns: ström i stället för stillbild (Mariehamns hamn), bild bara på operatörens egen sida (Steel FM, Apalängens fiskräknare), eller ingen `https` alls (Enäs i Kumlinge — se nedan). Svarar en bild inte alls byts den mot en direktlänk till operatören.

## Deploy till Cloudflare Pages

Sajten är helt statisk. Ingen backend, inga Pages Functions, ingen build. Allt körs i webbläsaren och all kameradata hämtas direkt från operatörerna.

Via CLI från repo-roten:

```bash
npx wrangler pages deploy
```

`wrangler.toml` pekar ut projektnamn och `pages_build_output_dir = "."`, så inga flaggor behövs.

Via Cloudflare-dashboarden med Git-integration: koppla repot och lämna **Build command** tomt och **Build output directory** som `/`.

Har projektet redan `npm run build` inlagt som build-kommando gör det ingen skada. `package.json` finns i repot utan beroenden och med ett `build`-skript som bara skriver ut en rad och avslutar med 0. Det tomma build-kommandot är ändå det renare valet.

Två saker att känna till på ett `https`-hostat bygge:

- **Enäs väderkamera i Kumlinge finns bara över `http`.** Webbläsaren blockerar den som mixed content. Kartan bäddar därför aldrig in den, utan visar en länk som öppnar bilden i ny flik — det är en top-level-navigering och fungerar. Ska bilden in i sidan krävs en proxy, alltså en backend, och det är medvetet bortvalt.
- **Allt annat tål hotlänkning.** Samtliga övriga bildadresser är kontrollerade 2026-08-13 med främmande `Referer` och cache-busting-parameter och svarar `200`. Sidan skickar `Referrer-Policy: no-referrer` för att inte trigga hotlink-skydd hos någon operatör.

Kartrutor kommer från OpenStreetMaps egna servrar och Leaflet från unpkg. Vill du slippa externa beroenden får du lägga in Leaflet i repot och skaffa en egen tile-källa.

## Resultat 2026-08-13

**48 punkter** efter sökning i officiella API:er, operatörers webbplatser, nyheter, integritetspolicyer, webcam-kataloger och OpenStreetMap.

Det är **inte** en komplett förteckning. Polisens gatukameror, de flesta kommunala verksamhetskameror, elva av landskapets femton väglagskameror och nästan all privat CCTV saknar publicerade koordinater.

### Publika bilder (13 platser)

Kartan visar **alla 48 punkter med känd plats** (13 med publik bild, 35 utan). Filtret **Endast publik bild** kan slås på. Kameror som nämns i öppna källor men saknar koordinater ligger bakom knappen **Utan känd plats**.

Dessa har en stillbild eller liveström som vem som helst kan öppna:

| Namn | Kommun | Operatör | Länk | Status 2026-08-13 |
| --- | --- | --- | --- | --- |
| Fintraffic väderkamera Eckerö (Överby), 3 vinklar | Eckerö | Fintraffic | [Liikennetilanne](https://www.liikennetilanne.fi/sv/kelikamerat/Ahvenanmaa/Eckero/tie-99999/Aland_Eckero) | Live JPEG |
| **Ålands Golfklubb, Kastelholm** | Sund | Ålands Golfklubb | [agk.ax](https://www.agk.ax/) | Live JPEG |
| Högskolan på Åland, Västra hamnen | Mariehamn | Högskolan på Åland | [ha.ax](https://www.ha.ax/om-hogskolan/webbkamera/) | Live snapshot |
| Mariehamns hamn | Mariehamn | Mariehamns Hamn Ab | [mariehamnshamn.ax](https://mariehamnshamn.ax/webbkamera/) | HLS-ström, ingen separat JPEG |
| ÅSS Marina | Mariehamn | Åländska Segelsällskapet | [segel.ax](https://segel.ax/https-content-meteobridge-com-cam-390eafc609cd4cd8654570a6e4cbe73a-camplus-jpg/) | Live JPEG |
| Kalders dammlucka | Jomala | Ålands Vatten | [vatten.ax](https://www.vatten.ax/vattentakter-och-vattenskydd/vattennivaer/webbkameror) | Live JPEG |
| Dalkarby vattenverk | Jomala | Ålands Vatten | [vatten.ax](https://www.vatten.ax/vattentakter-och-vattenskydd/vattennivaer/webbkameror) | Live JPEG |
| Lilla Båtskär, gruvtornet | Lemland | Ålcom / Leovind | [batskar.alcom.ax](https://batskar.alcom.ax/) | JPEG, last-modified 2024-09-27 |
| Enäs väderkamera | Kumlinge | Enäs | [home.aland.net/enas](http://home.aland.net/enas/vaderkamera.html) | Live JPEG (~1 min) |
| Lappo gästhamn | Brändö | Lappo på Åland | [lappo.ax/kamera](https://www.lappo.ax/kamera/) | JPEG, last-modified 2025-09-10 |
| Sottunga, färjfäste och gästhamn | Sottunga | Sottunga kommun | [sottunga.ax](https://www.sottunga.ax/) | Live JPEG |
| Steel FM studiokameror (inomhus) | Jomala | Steel FM | [WorldCam](https://worldcam.eu/webcams/europe/finland/32000-aland-islands-jomala-steel-fm-radio) | Listad, ingen JPEG hittad på startsidan |
| Fiskräknare, Apalängens våtmark (undervatten) | Mariehamn | Mariehamns stad / TiVA | [Fiskdata](https://fiskdata.se/raknare/live/live.php?locationId=276) | Live video/klipp |

Fintraffic har fortfarande **en enda** väderkamera på Åland i sitt öppna API (`C02590`). Kontrollerad mot hela `weathercam/v1/stations`-setet 2026-08-13: 810 stationer, en inom Ålands bounding box.

Aggregatorer som vadernu.com för Föglö, Godby, Kökar och Eckerö återanvänder närliggande kameror (ofta Sottunga) och räknas därför inte som egna punkter.

#### Uppföljning 2026-08-13

- **Ny kamera: Ålands Golfklubb i Kastelholm.** Klubben länkar stillbilden direkt från agk.ax under *Webbkamera*. Filen ligger hos webcams-skandinavien.de och uppdaterades samma dag. Windy har samma kamera som `1326439675`, men den kopian har stått still sedan 2025-07-22.
- **Sottunga har en egen direktlänk.** Kommunen publicerar stillbilden på `sottunga.ax/sites/default/files/webcam/webcam.jpg` (vattenstämpel `Sottunga_Guestharbor`). Windy-posten *Galejvikarna* är samma kamera. Punkten pekar nu på färjfästet, som är det bilden visar.
- **”Port of Mariehamn” hos Windy och meteoblue är fel namn.** Webcam `1605769969` är Högskolans takkamera, inte hamnens egen. Mariehamns hamn har fortfarande bara HLS-ström, ingen JPEG.
- **Två flöden är frysta men fortfarande publika:** Lilla Båtskär (senast 2024-09-27) och Lappo gästhamn (senast 2025-09-10).
- **Sökt utan träff:** Käringsund, Havsvidden, Silverskär, Sjökvarteret, Bomarsund, gästhamnarna i Kökar, Degerby, Rödhamn och Åva, Kraftnät Åland, Vind AX, samt katalogerna webcamgalore, webcamtaxi, skylinewebcams, see.cam, pictimo, allgeocam och worldcam. Landskapets väglagskameror har fortfarande ingen publik bildsida.

### Mariehamns flödesmätare (6, ingen publik bild)

Staden mäter gång- och fordonstrafik med kameror på **sex platser** längs Torggatan, Ålandsvägen och Stora gatan (MarshallAI / Kradient). Bilderna anonymiseras och raderas inom 48 timmar. Officiell monteringskarta: `docs/mariehamn-flodesmatare-karta-2025.pdf`.

Källa: [Flödesmätare, Mariehamns stad](https://www.mariehamn.ax/organisation-och-arbete/kommunikation-och-media/behandling-personuppgifter/flodesmatare).

### Namngivna myndighets- och stadskameror utan publik bild

Ålands landskapsregering använder väglagskameror för vinterväghållning. En offentlig rapport säger att det finns kameror på **femton ställen**. Nyhetskällor namnger:

- Eckerö Storby
- Prästö
- Långnäs
- Näfsby (Hammarland)

Målet i rapporteringen har varit upp till 20 kameror. Dessa har **ingen funnen publik liveström**.

Därutöver:

- **ANPR-pilot** sommaren 2026 vid färjfästena **Svinö** och **Degerby** (Föglölinjen). Ingen publik video.
- **Mattvätten i Korrvik** — stadskamera uppsatt juli 2026 efter vandalism.
- **Statens ämbetshus**, Torggatan 16 B — aula, dataskyddsbeskrivning.
- **ÅHS sjukhusområde**, Doktorsvägen 1 — kameraövervakning med skyltning, antal opublicerat.
- **Övernäs skola** och **Strandnäs skola** — utomhus/korridor enligt offentlig rapportering 2016.

Staden skriver också att kameraövervakning används i *några* verksamheter, utan att lista alla adresser. Polisen administrerar kameror på allmän plats i Mariehamn; platserna är inte offentliga. De posterna, plus elva namnlösa väglagskameror, ospecificerade kommunala kameror i Geta och Finström, samt privat CCTV utan adress, ligger i listan **Utan känd plats** på kartan (`data/aland-cameras-unlocated.json`).

Källor: [Nya Åland väglagskameror](https://www.nyan.ax/nyheter/nya-vaglagskameror-ger-snabbare-plogning/), [halkbekämpningsrapport](https://www.regeringen.ax/sites/default/files/attachments/page/Halkbek%C3%A4mpning%20p%C3%A5%20%C3%85land%20-%20Rapport.pdf), [ANPR](https://www.regeringen.ax/infrastruktur-kommunikationer/anpr-automatisk-nummerplatsregistrering), [Kameraövervakning i staden](https://www.mariehamn.ax/organisation-och-arbete/kommunikation-och-media/behandling-personuppgifter/kameraovervakning-staden), [Korrvik](https://www.alandstidningen.ax/nyheter/efter-upprepad-vandalism-nu-far-mattvaetten-kameror/1314419), [Ämbetshuset](https://www.ambetsverket.ax/dataskyddsbeskrivning-kameraovervakning-med-inspelning), [ÅHS](https://www.ahs.ax/om-ahs/integritetspolicy/kameraovervakning).

### Privata kameror (3 namngivna platser, ingen publik bild)

Privata kameror kartläggs bara när en **öppen källa namnger platsen**. Det finns inget offentligt register över hemma- eller butikskameror på Åland. Stängda strömmar söks inte.

På kartan:

| Namn | Kommun | Vad som är publikt | Publik bild |
| --- | --- | --- | --- |
| Mattssons, Von Knorringsvägen 2 | Finström | Nya Åland 2012: **11 inomhuskameror**; butiken publicerar koordinater | Nej |
| Ålandsbanken, Nygatan 2 | Mariehamn | Integritetspolicy: kontor *kan* ha CCTV med skyltning | Nej |
| Ålandsbanken, von Knorringsvägen 1 | Finström | Samma policy, Godbykontoret | Nej |

Ålandsbanken anger inte antal eller exakta fästen, så punkterna är kontorsbyggnaden, inte en uppmätt kamera.

Bakom **Utan känd plats**:

- Inomhuskameror i citybutiker längs Torggatan/Nygatan (2012, inga butiksnamn)
- Kommersiell CCTV utan förteckning — en installatör uppger **600+** montage på fem år, utan platslista
- Hemkameror på privat tomt — Datainspektionen beskriver att de är vanliga, men de får inte fånga gata eller granntomt och finns inte i något register

Källor: [Köpmän vill ha kameraövervakning](https://www.nyan.ax/nyheter/lokalt/kopman-vill-ha-kameraovervakning/), [Ålandsbanken integritetspolicy](https://www.alandsbanken.ax/integritet-villkor/integritetspolicy), [Mattssons kontakt](https://www.mattssons.ax/kontakt), [Alandia Lås & Larmteknik](https://llt.ax/overvakning/kamera/), [Otillåten kameraövervakning](https://www.alandstidningen.ax/nyheter/otillaten-kameraoevervakning-kan-ge-dryga-boeter/1339595).

### OSM-övervakning i Mariehamn (15 noder)

OpenStreetMap hade 2026-08-13 **15** noder med `man_made=surveillance` på Åland, alla i Mariehamn (centrum, stadshus, Självstyrelsegården, Österleden, Baltic-arenan m.fl.). Inga hastighetskameror (`highway=speed_camera`) hittades i samma utsnitt.

Det är **crowd-mapping**, inte en officiell förteckning, och täcker inte skärgården.

## Vad det här inte är

- Inte alla kameror på Åland. Butiker, hamnskydd, privata fastigheter och de flesta kommunala/landskapskameror saknar publik lista.
- Inte en sökning efter öppna IP-kameror, Insecam, Shodan eller andra stängda strömmar.
- Inte en instruktion för att koppla upp sig mot stängda kameror.
- Inte exakta fästen för landskapets väglagskameror, flödesmätarna eller bankkontorens CCTV — de punkterna är ungefärliga mot karta/adress.

## Källor / Sources

1. [Fintraffic Digitraffic weathercam API](https://tie.digitraffic.fi/api/weathercam/v1/stations) — CC BY 4.0
2. [Liikennetilanne.fi Åland](https://www.liikennetilanne.fi/sv/kelikamerat/Ahvenanmaa)
3. [OpenStreetMap Overpass](https://overpass-api.de/) — ODbL
4. Operator pages linked above, plus [Ålands Golfklubb](https://www.agk.ax/), [Sottunga kommun](https://www.sottunga.ax/), [Ålcom Båtskär](https://batskar.alcom.ax/), [Enäs Kumlinge](http://home.aland.net/enas/vaderkamera.html), [Windy Sottunga](https://www.windy.com/webcams/1600236268), [Fiskdata Apalängen](https://fiskdata.se/raknare/live/live.php?locationId=276), [Lappo kamera](https://www.lappo.ax/kamera/)
5. Åland government and Mariehamn public documents linked above
6. Webcam directories: WorldCam, SeeCam, meteoblue (Windy)
7. Private CCTV from news and privacy notices: [Nya Åland / Mattssons](https://www.nyan.ax/nyheter/lokalt/kopman-vill-ha-kameraovervakning/), [Ålandsbanken](https://www.alandsbanken.ax/integritet-villkor/integritetspolicy), [Datainspektionen via Ålandstidningen](https://www.alandstidningen.ax/nyheter/otillaten-kameraoevervakning-kan-ge-dryga-boeter/1339595)
