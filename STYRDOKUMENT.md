# STYRDOKUMENT – Simplify: omstart av P0-arkitekturen

**Version:** 2.0 (ersätter 1.4 när denna PR införlivas)  
**Datum:** 2026-12-11  
**Repository:** https://github.com/Northsw-spec/Simplify  
**Tillhörande instruktion:** [MASTERPROMPT.md](MASTERPROMPT.md)  
**Normativ målmiljö:** **Bforartists 3.5.1, dess faktiskt levererade bpy/EEVEE-runtime, Linux först.**  
**Förändringsstatus:** föreslaget genom befintliga Draft PR #1; denna text är ett produkt- och forskningsmandat, inte bevis för färdig funktion.

> **Överordnat beslut:** Bygg en **självständig, Murphy-inspirerad impostor** vars första verifierade egenskap är **helt kontinuerlig, ryckfri 360°-kamerarörelse från alla relevanta kameravinklar** i Bforartists 3.5.1 EEVEE. Den tidigare 324-vyers-/interpolerings-/skalarkitekturen är **en diagnostisk jämförelse, inte längre projektets förvalda lösning eller tekniska fundament**. Gå tillbaka till verifierbar projektionsgeometri. **P0-ORBIT före P1-BILDFIDELITET, EEVEE före Cycles**, oavsett alternativ som prövas.

## 1. Mål och icke förhandlingsbara kontrakt

### P0: orbit utan snapping – måste lösas först

En användare ska kunna rotera kameran kontinuerligt ett helt varv och över båda polerna, röra kameran i azimut, elevation och roll samt zooma inom ett uttryckligen testat användningsområde, **utan plötsliga visuella hopp** i visade ytor, orientering, siluett, alpha, djupordning, textur eller geometri. **Detta gäller både fri VIEW_3D-navigering och animerad/renderad kamera** i Bforartists 3.5.1 med EEVEE.

- Inget godkännande för att bara matematiska vikter är C1/C2, en shader kompilerar, några stillbilder liknar originalet eller en CI-matris är grön.
- En helt stilla, oskarp eller alpha-fadad bild som döljer verklig objektrotation får **inte** godkännas som P0; rörelse, perspektivförändring och igenkännbara objektfeatures måste följa kamerans förändring på ett rimligt, kontinuerligt sätt.
- Ett P0-fel är varje **tidsmässigt abrupt** artefakt, även när orsaken finns i ocklusion, textur, blending eller klippning. Rent statiska fidelitetsfel hör till P1.
- Testa även problematiska scenarier: exakt atlas-/axelgräns, 0°/360°, ±90°, kamerarullning, byte mellan två synliga ytor, nära/fjärrklippning, olika avstånd, negativa och icke-uniforma objekttransformer, sparad/återöppnad scen och verklig VIEW_3D-redraw.
- Inga tysta undantag för kamerans centrum, insida av skal/objekt, korta avstånd, andra viewportinställningar eller render-/viewportskillnader. **Om ett gränsfall är geometriskt odefinierat eller tekniskt omöjligt: markera BLOCKED, redovisa exakt domän och be projektägaren besluta eventuell avgränsning. Anta den aldrig själv.**
- Officiell status kan vara **NOT RUN**, **FAILED**, **PARTIAL** eller **VERIFIED**. Endast sista betyder att hela dokumenterade P0-matrisen och verklig interaktiv granskning passerats.

### P1: fidelitet – uttryckligen senare

Först efter P0: bättre bilddetaljer, texturer, flera material, geometrifidelitet, ljus, skuggor, reflexer, PBR, multi-slice och avancerad djup-/ocklusionskvalitet. P1-förbättringar får inte återinföra P0-hopp. **Djupdata och enkel source/occluder-geometri som behövs för att göra rörelsen kontinuerlig räknas däremot som P0-grundarbete**, inte som otillåtet förtida P1.

### Bforartists/EEVEE

- Målprodukten är ett installerbart traditionellt bpy-add-on i **Bforartists 3.5.1**. Läs faktisk versionssträng vid körning: tidigare Bforartists-binär har rapporterat **Blender 3.6.0 Alpha**; förväxla inte produktnumret 3.5.1 med ett garanterat identiskt Blender-API.
- Verifiera materialnoder, sockets, kamera-, Geometry-/Texture Coordinate-beteende, alpha-/blendmetod, displacement, clipping och VIEW_3D i **den faktiska målbinären** innan de blir arkitekturantaganden.
- EEVEE ('BLENDER_EEVEE' i målmiljön) först. **Murphys EEVEE Next-miljö/Blender 4.2–5.2 är inte en giltig direkt kompatibilitetsgaranti**. Ingen Cycles-implementation får ersätta EEVEE-P0.
- Linux är första plattform. Windows/macOS, Cycles och export blir separata mål med egna tester senare.

## 2. Fakta, öppna frågor och epistemisk disciplin

### Vad offentlig dokumentation faktiskt stödjer

Thomas R. Murphys *Imposter Cards: Nacho Time* beskriver **sex renderade vyer** (+/-X, +/-Y, +/-Z), packade i atlas; en **kameravänd, dynamiskt anpassad enplansvariant**; alternativ med **tre respektive sex fysiska plan**; och redigerbar pseudo-djupinformation. Hans demonstration och publicerade kommentarer berör virtuella projektionsytor, kameravektorer, swizzle, djupapproximation med tri-planar raycast samt att minska texturhämtningar genom att avgöra koordinater före sampling. Dessa är **byggstenar och observerade ledtrådar**, inte tillgång till hela originalshaderns nodgraf eller garanterad implementation.

- Referenser: [BCON26-föredrag](https://www.youtube.com/watch?v=qBPuZ-1StZc), [officiell dokumentation](https://superhivemarket.com/products/imposter-cards-nacho-time/docs), [produkt](https://superhivemarket.com/products/imposter-cards-nacho-time), [Murphys svar](https://blenderartists.org/t/imposter-cards/1639864), [befintlig källgranskning](docs/BCON26_SOURCE_AUDIT.md).
- Uppgiften är **beteende- och funktionsmässig rekonstruktion**, inte att påstå att privat eller proprietär shaderkod är känd. Om referensaddonen kan användas lagligt får den jämföras svartlådemässigt; kopiera inte oklart licensierade resurser.
- Sex ortografiska bilder är en **startpunkt för evidens**, inte matematiskt bevis för unik godtycklig 3D-geometri mellan alla nya vinklar. Vyer kan sakna dolda ytor och andra djupskikt. Mer sampling kan bli nödvändig efter uppmätt begränsning, aldrig som första reflex.
- En fysisk kameravänd quad, tre **virtuella** projektionsplan inuti shadern och tre **fysiska** korsande quads är **tre skilda konstruktioner**. Använd aldrig dessa termer omväxlande.

### Klassificering av varje arkitekturpåstående

För varje viktigt beslut skriv: **OBSERVERAT I KÄLLA**, **HYPOTES**, **MATEMATISKT VISAT**, **IMPLEMENTERAT**, **TESTAT I BFA EEVEE**, **TESTAT I FRI VIEW_3D** eller **INTE VERIFIERAT**, med direkt länk, testkommando och commit. Ett antagande får inte byta klass enbart för att det upprepas i en kommentar.

## 3. Arkitekturreset: det som uttryckligen överges som axiom

Följande är **inte krav och inte accepterad basarkitektur**, även om gammal kod/tester finns kvar:

1. **324 = 36 × 9 kameravinklar** som obligatoriskt captureformat. 324-capture-fusion är en alternativ benchmark, inte Murphys sexvygrund.
2. **C1 smoothstep, C2-spline eller fler vikter som den primära lösningen.** Sådan interpolation kan dölja hopp eller bromsa rörelsen vid bin-gränser utan korrekt geometrisk korrespondens.
3. **En statisk sexsidig box som ersättning för Single-Plane.** En fysisk kub/raster shell är inte en enda fysisk quad; en statisk box får vara forskningsalternativ, inte omdöpt single-plane.
4. **Transparent front-/backface-switching, backface-only eller SOFT_SWITCH** som generellt garanterad kontinuitet. Verklig EEVEE har visat near-/far-clip- och alpha-motexempel.
5. **Första synliga XYZ-träff, en djupbild eller ett fixerat kameracapture-avstånd** som komplett scenrekonstruktion. Dolda/revealed surfaces, oregelbunden geometri och parallax kvarstår.
6. **Kamerans 'TRACK_TO' mot scenskamera** som verifierad lösning i fri viewport. Separata renderkamera-/VIEW_3D-kedjor är en möjlig primär felorsak.
7. Att lägga på fler shadernoder, fler depth marches eller korrigera konstanta epsilons i samma felaktiga representation utan att prova en konkurrerande grundhypotes.

**Befintlig PR #1 är en historisk testbädd.** Behåll reproducerbara tester, source/original-referenser, atlasverktyg, rollback och verkliga EEVEE-motexempel. Frikoppla/ersätt gamla rendering paths när de förlorar mot en tydligare grundkonstruktion. Gamla 'PASS' får aldrig räknas som godkännande för en ny arkitektur.

## 4. De tre verkligt konkurrerande teknikspåren

Prova **små, oberoende vertikala prototyper** på samma asymmetriska fixture. Bygg **inte** en stor gemensam shader för alla tre innan något fungerar.

### Kandidat A – Murphy-inspirerad enplansprincip (förstahandsförsök, EJ bevisad)

- **En fysisk quad** som följer betraktarens riktning och anpassar sin skärmtäckning/skalning kontinuerligt. Återskapa kamerarelativ orientering **i shader/material där målversionen faktiskt stöder det**, eller använd annan verifierad deterministisk väg utan viewport-lag. Testa först med ett färgkodat plan, utan atlas.
- Skapa **sex ortografiska RGBA-vyer** av källans utvärderade mesh: +/-X, +/-Y, +/-Z, symmetrisk capture-frame, dokumenterad handedness, source-local XYZ och enhetskonvention.
- I materialet: bilda den verkliga synstrålen i **ett konsekvent objektslokalt rum**; konstruera de tre virtuella axelplanens projektioner och respektive +/-sidors UV med stabil ray/plane-matematik. För perspektiv: C+tD; för ortografi: parallella strålar. Uträkningen ska matcha en oberoende CPU-orakel.
- **Avgör fysisk rimlighet och synlighetsordning kontinuerligt i 3D-position/djup INNAN val av texturkoordinater.** Undvik godtycklig dominerande axel/nearest tile. Om valet av synlig yta är diskontinuerligt ska ett faktiskt geometriskt byte/disocclusion i källan förklara det, inte en indexavrundning.
- Bevisa korrekt **center, skala, kamerarullning, perspektiv och source-frame** på enkla analytiska former innan shadern utökas. Klippning och fysisk quad-täckning måste garantera att synliga strålar faktiskt rasteriseras.
- Om enbart sex RGBA-bilder saknar nödvändig korrespondens, dokumentera felet och introducera **det minsta** extra djup-/positions-/synlighetsunderlag som bevisligen behövs. Låtsas inte att färginterpolering kan återskapa osamplad geometri.
- **Releasekärna:** enplansläget måste vara *fysiskt enplansläge*, inte dolt skal eller tre överlappande plan.

### Kandidat B – tre fysiska plan och verifierad djupordning

Bygg en avskild tri-planär prototyp med samma sexvy-captures och korrekt per-plan/fram-/baksidesatlas. Syftet är att **falsifiera felaktiga antaganden i A** och kartlägga trade-off mellan shaderintersektion, raster coverage, transparens och skugg-/djupordning. Inget automatiskt produktbyte från enplanskravet; om B fungerar och A inte gör det, rapportera detta ärligt och begär beslut innan kärnkravet ändras. Tre plan får inte marknadsföras som en enda quad.

### Kandidat C – djup-/volymbaserad rekonstruktion när A/B avslöjar informationsbrist

Implementera vid behov en **verifierad** djup-/positionsrepresentation (en eller flera lager) och objektlokal strål-/ytträff. Välj mellan direkt ray marching, korrigerade virtual planes, hybrid eller annat **utifrån uppmätt korrekthet i BFA**, inte på förhand. Ett konservativt rastervolymhölje kan användas som **rasteriseringsstödyta** men får inte dölja att det är ett annat geometrieläge. Mät nära/fjärrklippning, första/andra ytan, transparenssortering och verklig scene-depth.

### Beslutsregel mellan spåren

Bedöm varje kandidat mot **samma kamerabanor, originalrendering, källmesh, testmiljö och resurslogg**. För att få gå vidare ska kandidaten visa (1) ingen konstgjord hoppning, (2) bibehållen reell vyberoende rörelse, (3) inga uppenbara alpha-/clipping-bortfall och (4) fungerande VIEW_3D + renderkamera. En metod får inte vinna genom att bli suddigare, stillastående eller helt transparent. När ett spår misslyckas, arkivera motexempel + beslut och gå vidare till nästa hypotes. **Ingen favoritarkitektur är skyddad från att kastas.**

## 5. Arbetsfaser och hårda grindar

| Fas | Arbetet | Utgångsvillkor |
|---|---|---|
| **R0 – Forskningsaudit** | Läs BCON26-källgranskning, officiell dokumentation, sexvy- och viewport-kod; märk säkert/okänt. Författa saknad evidens och icke-identifierbara antaganden. | Spårbar tabell; inga påståenden om privat shaderkod. |
| **R1 – Verklig BFA-baslinje** | En fysisk quad med kontrollerad orientering i **riktig GUI VIEW_3D** och renderkamera; utan atlas. Testa vilken gammal EEVEE shader-/displacement-/viewportväg som faktiskt fungerar. | Full yaw/pitch/roll utan att quad försvinner, hackar eller släpar; om inte: byt teknik, inte fler färgvikter. |
| **R2 – Sexvy / CPU-orakel** | Sex riktiga EEVEE-captures; korrekt objektlokal ray/virtual-plane, UV, orientering och väldefinierade förfall. | Samma numeriska svar CPU/EEVEE på kända strålar; ingen spegling/axelhopp vid gränser. |
| **R3 – Tre konkurrerande mini-POC** | Kandidat A först, B/C vid funna motexempel; asymmetrisk, konkav och genombruten källmodell; original↔proxy-test. | Både korrekt rörelse och lokal bildkontinuitet; jämför spåren och välj på evidens. |
| **R4 – Absolut P0-verifiering** | Hela 360° × elevation × roll × zoom, gränsvinklar, frame pacing, två rendering contexts och verklig GUI-interaktion med originals som referens. | **P0-ORBIT VERIFIED eller FAILED/NOT VERIFIED**; grind mot P1. |
| **R5 – P1 i EEVEE** | Först nu förbättra texturer, silhouette-fidelitet, PBR, multi-slice, skuggor, occlusion, atlas, LOD, join. | Varje förbättring återkör P0 och sin egen fidelitetsgate. |
| **R6 – Senare** | Cycles, export, batch/produktionspaket och andra plattformar. | Separat verifierad funktion, aldrig implicit stöd. |

**En misslyckad R1/R2 är en arkitekturvarning.** Rätta koordinatfel en gång med reproducerbart test; om samma klass av fel återkommer över två fokuserade korrigeringscykler ska ett särskilt arkitekturbeslut skrivas innan ytterligare komplexitet byggs. Detta är inte ett krav att vänta eller automatisk två-fix-gräns; det tvingar fram ett explicit val.

## 6. P0-acceptansmatris som inte kan spelas med

### Scener och källor

Minst: (A) färgkodad asymmetrisk kub med markerade axlar, (B) **Suzanne med asymmetrisk markör**, (C) konkav/genombruten geometri med skymd baksida, (D) tunt/trådliknande objekt, (E) objekt med rotation, negativ/icke-uniform skala, (F) två korsande objekt där scenocklusion kan byta ordning. Source måste vara dolt i proxy-rendering; originalet är en separat kontroll.

### Kamerabanor

- Minst ett *sammanhängande* 360°-varv i azimut vid olika elevationsnivåer inklusive över 0/360 och varje **implementerad** vy-/axelgräns; täta subgradiga steg runt varje gräns, även i baklänges riktning.
- Elevation -90° till +90° och **genom båda polerna** med **kontinuerlig kameralokal bas**, inte en ny world-up-look-at som själv hoppar.
- Roll 0–360° i 3D-vyn, både vid ekvator och poler; en synlig asymmetrisk orienteringsmarkör får inte plötsligt inverteras.
- Perspektiv och ortografi där stödda; off-axis/icke-centrerad vy; fast position med roterad kamera; varierande FOV/sensor. Testa från flera avstånd inklusive hölje-/near-/far-clip-gränser och camera/source-center-problemet.
- Flera navigationshastigheter och stoppa/starta kameran; **faktisk fri VIEW_3D** med dokumenterad bildsekvens/video och separat renderad/animerad sekvens. Båda måste fungera; headless renderer ersätter aldrig GUI-granskning.
- Spara/återöppna .blend och ta bort add-onen där det är meningen att färdigt material ska fungera fristående.

### Mätningar och mänsklig kontroll

- **Bildryck:** premultiplied RGBA-frame-differenser, alphasparkar, diskontinuerliga kontur-/depth-gränser, högpercentil och lokala toppar. Genomsnitt ensamt kan gömma ett litet men tydligt ryck.
- **Rörelsebevarande:** källa kontra proxy – bildhastighet över gränser, objektpunkters orientering/feature trajectories, optiskt flöde eller kalibrerade visuella markörer. En frusen/blurrad impostor kan få låg andra differens och ändå underkännas.
- **Rendergeometri:** faktiskt antal fysiska ytor, kameraförankring, depth-ordning, back-/frontface-clipping, transparent överlapp och eventuell extra korrigeringsgeometri.
- **Miljö och evidens:** exakt BFA-build/hash, EEVEE-inställningar, GPU/driver, objekt/scen-ID, original/proxy-vyer, kameratransformer, testkommando, Git SHA, misslyckade och passerade fall samt artefaktlänkar.
- **Passkriterium:** ingen observerbar artificiell snapping i **hela** matrisen och verklig GUI-granskning; dessutom icke-degenererad, rimlig kontinuerlig rörelse. En numerisk tolerans får användas för brusdiagnostik men är **inte** ett automatgodkännande som överskriver ett synligt fel.
- Hitta aldrig på ett globalt procenttal som frikänner P0. Ange begränsningar och status PER BANA/SCEN och som samlad P0-status.

Befintliga testinstrument i PR #1 (t.ex. 'scripts/smoke_orbit_multiaxis_p0_bfa.py', 'scripts/qa_orbit_fullsphere_suzanne_bfa.py', 'scripts/qa_viewport_orbit_interactive_bfa.py') är nyttiga **diagnoser** men inte releasecertifiering. Den senare GUI-skriptets skärmdump/PNG-tid är inte uppmätt live-FPS under verklig musnavigering.

## 7. Insikter från redan körda verkliga EEVEE-tester

Registrera dessa **som motexempel, inte som grund för fortsatt plåstringsstrategi**:

- 324-vyers C1-weighting kan sakta in vid capturebin. En experimentell C2-spline gav **bättre men ofullständigt** motion retention mot riktig Suzanne vid 310° (före/efter: C1 cirka **39,8/30,4 %**, C2 cirka **56,5/42,7 %**). Varken interpolering eller förbättrad frame-second-difference bevisar källtrohet eller full P0.
- Att visa **endast skalets baksida** gav samma pixelbild som tidigare väg i 15 provpositioner men **försvann vid kort bortre klippavstånd** (alpha 0 mot ungefär 0,502 för den äldre vägen).
- Första 'SOFT_SWITCH' misslyckades i riktig EEVEE: vid skalnära kameraposition ca 2,8 gav den alpha ca **0,451** i stället för 0,5 eftersom den närmare ytan låg på fel sida om near clip. Korrigeringar av dynamiska near-/far-plan i en GUI-viewport återstår att bevisa.
- Dessa fynd motiverar **testa en annan primär projektion och fysisk representation**, inte påstå att den nuvarande statiska skalshadern är Murphy-återskapad.

Se [P0-hypotesmatrisen](docs/P0_HYPOTHESIS_MATRIX.md) för de 18 redan registrerade riskklasserna och testarnas faktiska begränsningar. Nya hypoteser får tillkomma, även som motargument mot valda kandidater.

## 8. Utvecklingshygien, säkerhet och GitHub

- Jobba vidare i **Draft PR #1, 'feature/bfa351-impostor-foundation'**, tills användaren uttryckligen beslutar annat. **Ändra inte 'main', mergea inte och skapa inte ny PR** utan separat instruktion. Gamla dokument finns i 'main'; nya versioner ska vara diffade mot den basen och införlivas genom korrekt review.
- Förändringar ska vara fokuserade och atomära, helst en logisk commit per verifieringssteg. Inget passivt väntande på Actions, dyra obegränsade renderingar, upprepad statuspollning eller tomma 'framsteg'. Parallellisera hypotesgranskning med korta lokala tester; lång fullsfärssvit endast vid explicit grind.
- **Behåll originalmesh, objekt, kamera, material och användarfiler intakta**. Ingen tyst radering, dolda rester, korrupt cache eller atlas-överskrivning. Fel ska återställa scenen atomärt och visa varför ett test/operation avbröts.
- Beräkna atlasminne, nodantal, unika textures och renderkostnad före allokering; sätt explicita budgetar. Avbryt om det inte säkert kan slutföras. Använd deterministiska fixtures och tydliga dataformat.
- Installationen, registrering/avregistrering, undo/restore och save/reopen ingår i relevant integrationsgrind. **Kodsynlighet är aldrig renderverifiering**.
- Rapportera alltid: HEAD/PR, vilken grundhypotes som prövats, kodfiler/commit, körda PASS/FAIL, ej körda tester, observerat motexempel, vad som övergivits, nästa falsifierande experiment, kostnad.
- Käll- och upphovsrätt: inga olicensierade shadergrafer, butikspaket, filmer eller användartillgångar i publikt repo. Om tredjepartsimplementation är GPL eller liknande: verifiera *exakta* villkor innan återanvändning.

## 9. Definition of Done

**P0 har endast status VERIFIED när:**

- [ ] Ett validerat enplansläge – eller en av projektägaren uttryckligen accepterad annan arkitektur – finns och dess verkliga fysiska geometri är korrekt beskriven.
- [ ] Hela P0-kameramatrisen körts mot **riktig** Bforartists 3.5.1 EEVEE med skilda original- och proxysekvenser och dokumenterade misslyckade testfall/risker.
- [ ] Faktisk fri VIEW_3D, inte endast scenkamera-rendering, visar upprepade fulla varv och pol-/zoom-/rollrörelser **utan observerbar snapping eller viewport-lag orsakad av add-onen**.
- [ ] Synlig objektrörelse är jämförbar med originalets riktning och tempo och är inte gömd genom frusen bild, blur, fade eller godtycklig alpha.
- [ ] Användarens scene state/objekt bevaras; spara/öppna och Restore fungerar.
- [ ] Inget känt blockerande P0-fel är märkt som enbart P1, och otestade fall framgår uttryckligen.
- [ ] Resultat granskas, dokumenteras och godkänns av projektägaren innan P1 aktiveras.

**Status vid dokumentersättningen: P0 NOT VERIFIED.** Detta är ett omstartsmandat, inte en leverans av Murphys färdiga teknik.
