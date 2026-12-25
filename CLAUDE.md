# Ladetjek – håndbog for Claude

- Brugeren er ikke teknisk: svar på dansk, kort og uden fagsprog. Alt skal være håndfrit for brugeren.
- Repoet er **offentligt**: læg aldrig forbrugsdata, navne, adresser, nøgler eller andet privat her. Filer fra Eloverblik må ikke gemmes i repoet (heller ikke som test).
- `index.html` er hele appen. `opdater.py <mappe>` laver `priser.json` (spotpriser 14 mdr. og 32 netselskaber). Skifter et netselskab priskode, rettes det i `NET`.
- `.github/workflows/side.yml` henter priser kl. ca. 13.40 og 21.23 dansk vintertid, gemmer dem og lægger siden ud. Alt på `main` går i drift med det samme. De daglige commits holder også planen i live (GitHub slår den fra efter 60 dage uden aktivitet).
- `find` (finder bilen i målerens forbrug) er samme metode som `delBilHus` i `side-kort.js` i `hjemmeserver`; ret begge steder.
- Test siden i en browser før push. Brug aldrig force push.
