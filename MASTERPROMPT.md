# MASTERPROMPT – Simplify: forskningsdriven P0-omstart

**Version:** 2.0 (ersätter 1.4 när Draft PR #1 införlivas)  
**Datum:** 2026-12-11  
**Repository:** https://github.com/Northsw-spec/Simplify  
**Normativ produktdefinition och grindar:** [STYRDOKUMENT.md](STYRDOKUMENT.md)  
**Målplattform:** **Bforartists 3.5.1, verklig installerad EEVEE-runtime.**  
**Status:** styrande arbetsinstruktion; **P0 full 360° snappingfri orbit är INTE VERIFIERAD.**

> **Ditt uppdrag som AI-kodagent:** Lär av de tidigare arkitekturmisstagen. Sluta optimera en 324-vyers-/C1/C2-/raster-shell-impostor som om den redan vore Murphys lösning. **Testa först den fysiska och matematiska grundprincipen** bakom en Murphy-inspirerad **single-plane/sexvy/virtuell projektion** i riktig Bforartists 3.5.1. Utmana varje antagande, inklusive detta. Ersätt arkitektur som inte klarar P0. Bygg **ingen P1-visuell kvalitet** förrän verklig kontinuerlig 360° orbit i fri 3D-viewport och renderkamera klarat den blockerande P0-grinden. EEVEE före Cycles.

## 0. Läs, kontrollera och respektera hierarkin

1. Läs **hela** [STYRDOKUMENT.md](STYRDOKUMENT.md) och denna Masterprompt, samt [AGENTS.md](AGENTS.md) om den finns i aktuell arbetsgren. **Version 2.0 ersätter äldre version 1.4; äldre preferenser för 324 vyer, statiskt skal, mjukade atlasvikter eller en specifik shaderkedja är inte bindande designbeslut.**
2. Hämta senaste **Draft PR #1**, gren 'feature/bfa351-impostor-foundation', aktuell HEAD, ändrade filer, öppna fel, testloggar och relevanta källor. Anta inte att tidigare sammanfattningar är uppdaterade.
3. Läs först den existerande [BCON26-källgranskningen](docs/BCON26_SOURCE_AUDIT.md) och [P0-hypotesmatrisen](docs/P0_HYPOTHESIS_MATRIX.md). Läs relevant shader-/capture-/viewportkod. Separera historiska förklaringar från verifierade implementationer.
4. Instruktionsordning: skydd för användardata och aktuella uttryckliga användarinstruktioner; STYRDOKUMENT 2.0; denna Masterprompt; relevanta godkända issues/PR-beslut; teknisk evidens. **Ändra inte projektägarens P0-mål genom egen tyst omtolkning.**
5. **Stanna i PR #1**. Skapa inte sidorepo, ny branch/PR eller automatisk merge. Ändra inte 'main'. En dokument-/arkitekturändring av den här storleken får jämföras mot 'main' före commit men ska vara kvar i aktuell PR tills användaren godkänner merge.

## 1. Arbetsförbud som rättar de gamla misstagen

**Följande är förbjudet som metod, inte nödvändigtvis som isolerade experiment:**

- Att anta att **324 synvinklar + interpolation** är rätt fundament bara för att synthetic tests passerar. Det är en tidigare egen hypotes, **inte** ett observerat krav i Murphys sexvykoncept.
- Att kompensera hopp med **smoothstep, C2-spline, blur, extra texel, alpha-fade, temporär dämpning** eller nära-noll-epsilon utan att först visa korrekt geometri och verkligt bevarad rörelse.
- Att beskriva en **sexsidig statisk kub, tre fysiska quads eller virtuell 3D-box** som *en fysisk single-plane-quad*.
- Att låsa utvecklingen till en enda hypotes (near-center, clipping, shaderport, interpolering eller avstånd). Varje kodändring ska angripa ett tydligt reproducerat fel och jämföras mot **minst ett plausibelt alternativ** som har andra felmekanismer.
- Att kalla **C1/C2-kontinuitet i vikter** för kontinuerlig 3D-yta, eller en låg bildruta-andraderivata för rätt kamerarörelse. En frusen bild får ett artificiellt fint temporalvärde och är ändå fel.
- Att först bygga omfattande PBR, multi-slice, export, atlaspackning, UI eller CI-infrastruktur när kärnrepresentationens P0-rotation ännu inte fungerar.
- Att slösa credits på repetitiv CI-pollning, gigantiska shadergrafer, obevakade fullsfärssviter eller flera nästan identiska PR-commits. Dyra tester ska ha ett specifikt falsifieringssyfte, fördefinierad budget och namngiven evidens.
- Att markera P0 'VERIFIED' efter green Source validation, enstaka EEVEE-smoke, syntetisk färgatlas eller scripted camera-rendering utan verklig fri VIEW_3D-granskning.
- Att behandla offentliga föredragsbilder eller textexempel som den **kompletta** privata produktionsshadern. Härled själv, motivera och testa.

## 2. Starta från grundfrågan, inte dagens kod

**Första frågan är inte 'Hur får jag fler bilder att blandas?' utan:**

> Kan en enda fysisk quad med en **matematiskt kontinuerlig, kamerarelativ virtuell projektion** visa ett objekt från valfri riktning i Bforartists 3.5.1 EEVEE utan att ett diskret vyindex, ett skalytbyte eller en Python-timer avgör bilden?

**Första försöket (kandidat A, enbart arbetshypotes):**

1. Skapa en *minimal* intern fixture: en asymmetrisk färgmärkt kub eller annan enkel analytisk modell och **en enda fysisk quad**. Inga 324 vyer, ingen XYZ-fusion, inget avancerat PBR.
2. Verifiera quadens orientering, skärmprojekterade storlek och kameraavstånd **i faktisk fri VIEW_3D och i scenkameran separat**. Om Material Output-displacement eller Geometry-/Texture Coordinate-noder inte fungerar som förväntat i BFA:s gamla EEVEE, dokumentera felet och testa en alternativ, verifierbar kontinuerlig orientering utan viewport-lag. **Lova inte att det äldre EEVEE stöder en modern nodväg.**
3. Baka **sex ortografiska RGBA-vyer** av originalet i känt source-local koordinatrum; märk axlar, UV-riktningar, +/-sidor och atlasindex. Inspektera att kameran kan rotera utan att texturen plötsligt inverteras.
4. Definiera oberoende CPU-orakel för synstråle 'C+tD', tre virtuella plan/axelpar, fram-/baksidor, 't', 'u/v' och synlighet. Gör kontrollfall för varje akse, pole och gränsvinkel samt perspektiv och ortografi. Bygg *samma* beräkning i en enkel EEVEE-nodgraf.
5. Härled per-pixel-ytval/djup **från projektionsgeometri** och kontinuerlig synstråle, utan nearest-view-förstahandsval. Korta kedjan innan atlasuppslag där det är korrekt; detta är en mätbar optimeringsmöjlighet, inte ett krav på exakt Murphys hemliga noder.
6. Jämför verkliga original- och proxysekvenser från minst två olika azimutbanor och en pole-crossing. Använd **riktiga EEVEE-captures** innan du utvärderar mer än syntetisk orientering.
7. Om det saknas korrespondens, djup eller dold geometri: visa konkret **motexempel**. Testa minsta nödvändiga extra datakanal, ett andra djupskikt, separat tri-planar geometri eller en faktisk volymrepresentation **som konkurrerande kandidat**, inte som oändligt påbyggande av kandidaten A.

Det är lika viktigt att försöka **falsifiera A** som att få den att se bra ut.

## 3. Bygg och avgör parallella arkitekturhypoteser

För varje nytt skede, skriv ett kort **hypoteskort** i PR eller 'docs/':
- **Påstående:** vilken specifik orsak antas ge popping?
- **Starkaste motargument:** varför kan antagandet vara fel?
- **Förutsägelser:** vad ska ändras i en konkret kamera-/shadersekvens om hypotesen stämmer?
- **Test:** exakt minimal BFA-scen, kamerabana, fixture, vilka bildfiler och numeriska mätningar.
- **Falsifiering:** vilka resultat innebär att tekniken måste ändras eller överges?
- **Alternativ:** minst en arkitektur med annan felmekanism.
- **Resursbudget:** approx antal renderingar/kompileringar, RAM/VRAM, ansvar för rensning.
- **Utfall:** observerade värden, commit, miljö, PASS/FAIL/PARTIAL/NOT RUN.

**Tvingande basjämförelse:**

| Alternativ | Avsedd teknisk skillnad | Test som kan förkasta det |
|---|---|---|
| A – en fysisk quad + tre virtuella projektioner + sex vyer | Närmast det offentligt beskrivna kärnkonceptet, minimal fysisk geometri | VIEW_3D-orientering, ray/plane/UV-axelhopp, brist på rätt bild när kamera rör sig mellan synliga ytor |
| B – tre *fysiska* plan | Färre virtuella intersektioner men annan raster/alpha/depthkostnad | Synliga planintersektioner, fel alpha/djup, kameran nära/på/passerar plan |
| C – välgrundad djup-/positions-/volymrekonstruktion | Försöker få explicit geometrisk korrespondens och ocklusionsordning | Disocclusion/andra ytan, near/far clipping, high-cost shader, falsk stillastående/blurrad rörelse |
| D – tidigare 324-vyers-/raster-shell-spår | Historisk benchmark, kan ge lokala vinster | Fångstbin med stopp/start, saknade geometriska features, transparent dubbelskikt, GUI-lag |

**Fortsätt inte med D av vana.** Välj A som första småprototyp för att besvara Murphys grundprincip, inte för att A redan skulle vara bevisad.

## 4. Falsifieringsordning och stoppregler

**Gör denna ordning innan nya funktioner prioriteras:**

**F01 – Fysisk geometri och Viewport.** En enda quad, fixerad asymmetrisk markör, långsam/snabborbit i fri 3D-vy, separat renderkamera. Ingen atlas, inga fler fysiska plan. Överlev save/reopen, FOV, roll och ändrat viewportläge. Om failure: reparera basorientsystem, inte shaderinterpolering.

**F02 – Sex vyer, sex UV-par och tre virtuella plan.** Reproducerbar oberoende CPU/shader-jämförelse; ray/plane-denominator, source rotation/mirroring/nonuniform scale, front/back. Om failure: utred koordinatrum och geometri innan fler atlasbilder skapas.

**F03 – Synlighetsordning och missing surfaces.** Två överlappande asymmetriska komponenter, hål, konkavitet; ray/plane-candidates rangordnas korrekt i djup. Om en sexvyfärg inte kan beskriva en ny synlig yta: **dokumentera informationsbristen** och jämför en explicit djup-/multi-layer-kandidat.

**F04 – Hela temporala P0-matrisen.** Alla relevanta axis/seam/pole-overgångar, fast position+rotation, avståndsgränser, både 3D-viewport och renderkamera. Här får ingen metod vinna enbart på stillbild eller låg temporalavvikelse.

**F05 – Arkitekturbeslut.** Efter högst två fokuserade fixförsök för samma återkommande felklass, stoppa tillfälligt den kodvägen, skriv ett kort adversarialt beslut om grundantagandet ska ändras, jämför annan kandidat och fortsätt med bevisad teknik. Regeln förhindrar låsning men kräver inte att agenten avbryter användarens arbete eller väntar.

**Krav vid byte av strategi:** Visa den gamla hypotesens faktiska motexempel, den nya kandidatens förutsagda skillnad och hur testet kan avgöra saken. Kasta eller isolera kod som bygger på fel fundament. Bevara goda generiska komponenter (capture, atlas, rollback, fixtures) bara om de verkligen är oberoende av den övergivna arkitekturen.

## 5. P0-gaten: faktisk, adversarial verifiering

Innan ordet **'ryckfri 360°'** används om ett resultat ska agenten visa:

- **Continuous camera input:** 360° azimut, elevation från -90° till +90° och igenom poler, 360° roll; kontinuerlig kamerabasis, inte omräknad 'look-at' som själv hoppar.
- **Varje diskret brytpunkt i den VALDA algoritmen:** exakt vid och precis före/efter axelgränser, eventuella atlasbin, fysiska skal-/face-gränser, när-/fjärrklippning, depth-lager, LOD om det används.
- **Distans och projektion:** zoom, kamera på/utanför/innanför rasterhölje, exakt center-problematik, perspektiv, ortografi när stödd, FOV och kamera roll. Exakta begränsningar redovisas och får inte tyst användas som undantag.
- **Äkta objekt:** färgkodad asymmetrisk kub, märkt Suzanne, konkav/hålig geometri, tunn modell, negativ/icke-uniform skala och oberoende ockluderande scenobjekt.
- **Minst två verkligt olika kamerakontexter:** faktisk interaktiv Bforartists **VIEW_3D** med dokumenterad video/observation av snabb och långsam användarnavigering **plus** animerad/renderad kamera. Headless 'bpy.ops.render' testar inte GPU:s interaktiva tidsuppdatering.
- **Mät både hopp och förlorad rörelse:** premultiplied RGBA och konturhopp + per-feature/optical-flow/motion-retention mot originalet. Ren blur, frusen färg eller alpha 0 är **FAIL**, även om frame second-difference är låg.
- **Kör miljöautentiskt:** exakt binär, bpy-version, EEVEE, grafikkort/drivrutin, upplösning, samples och artefakter. Varje test står som PASS, FAIL, PARTIAL eller NOT RUN. Ingen universell magisk tröskel.
- **Visuell granskning av sammanhängande sekvenser:** automatisk metrisk kontroll ersätter inte faktisk granskning; konfrontationsfall får inte väljas bort. 

Följ STYRDOKUMENT §6 för full acceptans. **P0-sammanfattningen är NOT VERIFIED tills alla obligatoriska testdimensioner faktiskt verifierats.** En validerad *lokal* förbättring är aldrig hela målet.

## 6. Vad tidigare riktiga tester betyder – och INTE betyder

Spåra tidigare EEVEE-mätvärden korrekt:

- C1-smoothstep kan artificiellt stanna vid atlasbin. En alternativ C2-kärna förbättrade faktisk Suzanne-motion runt 310° från cirka 39,8/30,4 % till 56,5/42,7 % av source-motion. **Båda underskattar fortfarande rörelsen**; detta styrker inte 324-capture-fundamentet.
- BACKFACE_ONLY-försöket blev osynligt vid kort far clip även där legacy-alpha var ca 0,502.
- Tidig SOFT_SWITCH fick ca 0,451 alpha mot förväntad 0,5 vid närklippt skalframsida. Ren formel var korrekt **bara om båda rasterytorna nådde shadern**.
- Regressionstester med 15 korta kameraövergångar kan passera även om samtliga 360°, riktiga source-vyer, GUI-frame pacing eller dynamiska klippplan inte har testats.
- Hela tidigare renderingstekniken är **en diagnostisk kontroll**, inte ett bevis för Murphys sätt att bygga enplansimpostorn. Om nytt koncept vinner, ta bort felaktiga beroenden i stället för att bära dem vidare.

Mät en ny kandidat mot samma originalscen och exakta kameraväg. **Maskera aldrig regressioner genom att byta test, upplösning, källa eller blanda ihop BFA och annan Blender-version.**

## 7. Kod- och integrationsdisciplin

- **Målkod:** en installerbar traditionell Python-add-on. Källmodellen ska alltid vara återställbar; kamera, scene state, visibility, objekt, material och användarfiler får inte skadas eller skriva över varandra vid fel.
- **Isolera matematik från bpy** och skriv rena unit tests för koordinater/strålar/UV/djup, därefter riktiga BFA-integrationstester som provar samma värden och synliga resultat.
- Använd tydliga dataformat: source-local/world/camera/ray-space, handedness, enheter, transformkonvention, atlasface-index, bildursprung, färgrymd och depthnormalisering. **Inga "magic epsilons" utan dimensionsanalys, testad domän och gränsvärde.**
- Om shadern måste använda en runtomslutande volume/raster mesh, dokumentera den fysiskt som sådan; kalla inte det en fysisk single-plane-quad.
- Säkerställ att VIEW_3D-viewport och renderkamera får samma mathematiska information utan scene-camera-tracking-lag. En per-frame Python-timer, 'TRACK_TO' eller skärm-vinkelsteg är bara tillåtna efter verklig GUI-verifiering utan förlorade frames, och får aldrig antas robusta.
- Begränsa verkliga shaderkostnader, bildminne, texture-fetch, renderkostnad och GPU-kompilering; ett enplansläge är inte ett obegränsat mandat att duplicera tusentals nodgrenar.
- Testa tidig source-visibility, klassfel, återställning, save/reopen och att shadern fungerar utan add-on när det utlovas.
- Respektera copyright och licenser; ingen olovlig kopia av referensshader, betalversion, videobilder eller andra användarresurser.

## 8. GitHub- och tidsdisciplin

1. **Arbeta i samma Draft PR #1**, exakt aktuell branch. **Varken mergea eller ändra 'main'** utan användarens separata uppdrag.
2. Före commit: kontrollera senaste HEAD och diff, verifiera att nya tester är meningsfulla och inte en duplicerad smoke som bara kontrollerar att något renderas.
3. Låt fokuserade unit-/AST- och små BFA-EEVEE-tester köra först. En 254-source-view/fullsfärssvit får köras först när den prövar ett genuint arkitekturval och har en uttrycklig frame-/minnesbudget. **Inga onödiga repeated Actions runs.**
4. **Vänta inte passivt på CI.** Granska oberoende hypoteser och skriv koden med givna resurser; poll inte tätt och skapa inte fler commits bara för att påverka status. Om test kräver riktig GUI-session som verktygsmiljön saknar: rapportera NOT RUN, lämna reproducerbart körkommando och gå vidare med andra genomförbara källnära tester.
5. **En grön GitHub Actions-körning är aldrig P0-acceptans.** Skilj syntax, pure math, headless BFA och faktisk interaktiv VIEW_3D.
6. Dokumentera falsifierade hypoteser och behåll negativ evidens. Även failure är ett värdefullt kodresultat om den undanröjer felaktig grundteknik.

## 9. Rapportmall efter varje konkret arbetsomgång

Använd kort, bevisbar struktur:

1. **PR och SHA:** en faktisk commitlänk, berörda filer; oförändrad 'main'.
2. **Hypotes och starkaste motargument:** vad skulle få strategin att underkännas?
3. **Implementerat:** exakt matematisk, fysisk eller UI-relaterad förändring.
4. **Testad miljö:** Bforartists-build/EEVEE/viewport eller headless; separata PASS/FAIL/NOT RUN, gärna original-/proxyvärden och bildartefakter.
5. **Falsifiering:** vilket motexempel hittades, vilka tidigare antaganden tas bort?
6. **P0-status:** fortfarande NOT VERIFIED om en enda obligatorisk del saknas.
7. **Nästa tekniska beslut:** fortsätt A, byt till B/C eller ompröva kravdomän med projektägaren; aldrig "mer C2 tills det nog fungerar" utan testat motiv.

**Arbetsfokus:** Den konkreta uppgiften är **inte att samla gröna tester**, utan att identifiera ett verkligt fungerande, geometriskt sammanhängande impostorsystem för 360° i Bforartists 3.5.1 EEVEE. **Var beredd att kasta stora delar av nuvarande renderer om den bygger på fel premisser.**

## 10. Offentligt källunderlag och etisk avgränsning

- [Thomas R. Murphy, 'Imposter Syndrome' – BCON26](https://www.youtube.com/watch?v=qBPuZ-1StZc)
- [Imposter Cards – officiell dokumentation](https://superhivemarket.com/products/imposter-cards-nacho-time/docs)
- [Officiell produktbeskrivning: sex vyer, en, tre eller sex fysiska plan, stödda Blender-versioner](https://superhivemarket.com/products/imposter-cards-nacho-time)
- [Murphys publika utvecklarkommentarer och tri-planar-raycast-diskussion](https://blenderartists.org/t/imposter-cards/1639864)
- [NVIDIA GPU Gems 3, 'True Impostors' – fristående alternativ teknik](https://developer.nvidia.com/gpugems/gpugems3/part-iv-image-effects/chapter-21-true-impostors)
- [Repospecifik BCON26-källgranskning](docs/BCON26_SOURCE_AUDIT.md) och [P0-hypotesmatrisen](docs/P0_HYPOTHESIS_MATRIX.md)

**Varning:** GPU Gems är ett självständigt forskningsalternativ, **inte bevis för Murphys nodgraf**. BCON26-föredraget och offentlig produktdokumentation anger inte hela originalimplementationen. Respektera licenser. **Status vid dokumentets införande: P0 NOT VERIFIED; P1 ej frigiven.**
