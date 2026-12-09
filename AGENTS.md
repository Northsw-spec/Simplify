# Instruktioner för kodagenter – Simplify

**Obligatoriskt:** Läs **[MASTERPROMPT.md](MASTERPROMPT.md)** och **[STYRDOKUMENT.md](STYRDOKUMENT.md)** i roten innan kod skrivs, test påstås passera eller PR granskas. Båda är styrande för hela projektet.

## Projektets absoluta gränser
- Mål: **Bforartists 3.5.1**, baserat på Blender 3.5.1; verifiera mot 3.5-API.
- Målfunktion: **verklig perspektivberoende single-plane impostor**, med sex ortografiska källvyer. Tre korsande fysiska plan i prototypen är inte samma sak.
- Bevara originalobjekt och all användardata, även efter bakfel och avbrott.
- Separera kunskap som **observerats** i BCON26 från **härledda** algoritmer och **faktiskt testad** kod.
- Varken grön CI, enhetstester eller importerbar Python-kod innebär att add-onen fungerar i Bforartists.
- Behåll aktiv PR/branch enligt användarens instruktioner. Skapa inte sidorepon eller onödiga parallella PR:er.
- Undvik passiv väntan på CI, återkommande statuspollning och långa icke-motiverade körningar; använd minsta relevanta test.
- Redovisa commit, ändrade krav-ID:n, körda/ej körda tester och kvarvarande risker efter varje arbetsomgång.

## Innan en ändring markeras klar
1. Kontrollera vilket F-ID och vilken milstolpe som ändringen uppfyller.
2. Inspektera faktisk HEAD, kod och relevanta tidigare testresultat.
3. Kör snabba matematik-/syntaxprov och riktiga 3.5.1-integrationstester när verktygsmiljön finns.
4. Rapportera **NOT RUN** för tester som inte exekverats. Hitta inte på verifiering.
5. Undvik att maskera en ofärdig huvudshader med dekorativ UI, placeholder eller konventionell billboard.

## Repositorystatus när instruktionerna först skapades
- `main` innehåller styrdokumenten och en enkel README.
- Öppen **draft PR #1**: `feature/bfa351-impostor-foundation`, en ofullständig sexvyers-/treplansprototyp.
- Denna status är historisk kontext och måste kontrolleras mot GitHub vid varje nytt arbetstillfälle.

**Vid konflikt mellan denna korta fil och de fullständiga dokumenten gäller de fullständiga dokumenten, med användarens senaste explicita instruktion som styrande.**
