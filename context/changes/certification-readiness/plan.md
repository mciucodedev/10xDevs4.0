# Gotowość do certyfikacji 10xBuilder: plan implementacji

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Zamknąć braki względem wymagań 10xBuilder i wysłać zgłoszenie w terminie 3 (10 stycznia 2027, 23:59).

**Architecture:** Bez zmian w architekturze: Django renderowane po stronie serwera, SQLite, Leaflet. Dochodzą edycja i usuwanie własnych miejsc przez użytkownika, testy przeglądarkowe w osobnym katalogu `e2e/`, działające CI i brakujące dokumenty w `context/foundation/`.

**Tech Stack:** Python >=3.14, Django >=6.1.2, SQLite, Leaflet 1.9.4, `uv`, mypy strict, Playwright for Python (nowa zależność dev), GitHub Actions, Fly.io.

**Spec:** `.claude/skills/10x-idea-check/references/10xdevs-4-certification.md` (wymagania), `10xdevs-4-dates.md` i `assessment-guide.md` w tym samym katalogu, `context/foundation/prd.md` (produkt).

## Stan na 2026-12-28

Termin 2 (6 grudnia 2026), wpisany w PRD i AGENTS.md, minął. Został termin 3. Wyróżnienie było możliwe tylko w terminie 1.

### Wymagania obowiązkowe

| Wymaganie | Stan | Dowód / brak |
|---|---|---|
| Kontrola dostępu | Spełnione | Rejestracja, logowanie nazwą lub e-mailem, `login_required`, próg 3 ocen, panel admina. |
| CRUD | Spełnione formalnie, słaby punkt | `Place`: użytkownik tworzy i czyta, ale edytuje i usuwa tylko admin w `/admin/`. `Rating` nie ma usuwania, `SavedPlace` nie ma edycji. Żaden zasób nie ma pełnego CRUD w interfejsie użytkownika. → Task 2 |
| Logika biznesowa | Spełnione | `places/services.py`: godziny otwarcia (także po północy), reguła 90 dni, łączenie filtrów, sortowanie po odległości, próg ocen. |
| Dokumenty kontekstowe | Spełnione, niepełne | Są `prd.md`, `tech-stack.md`, `shape-notes.md`, plan i dziennik decyzji. Brak wymienianych jako przykład („np.") `infrastructure.md` i `roadmap.md`. → Task 5 |
| Test z perspektywy użytkownika | Spełnione formalnie, słaby punkt | 106 testów, w tym żądania HTTP przez Django `Client`. Żaden nie uruchamia przeglądarki, więc `map.js`, czyli główny ekran, jest bez testów. → Task 4 |
| Zestaw testów na ryzyko z planu testów (lekcja 4.1) | Brak | Nie istnieje `context/foundation/test-plan.md` (lekcja 3.1). → Task 3 |

### Poza listą obowiązkową

| Element | Stan |
|---|---|
| Wdrożenie w chmurze | Aplikacja na Fly jest wyłączona (0 maszyn), adres nie odpowiada. Opis odznaki mówi o „wdrożeniu na chmurę", a lista wymagań traktuje publiczny URL jako opcjonalny. `assessment-guide.md` odnotowuje tę sprzeczność. → Task 6 |
| CI | Na GitHubie nie ma ani jednego uruchomienia. Odtworzone lokalnie środowisko z `ci.yml` wywraca 53 ze 106 testów: bez `DJANGO_DEBUG` działa `SECURE_SSL_REDIRECT` i testy dostają 301. Z `DJANGO_DEBUG=1` przechodzi 106/106. → Task 1 |
| Deploy workflow | Rusza przy każdym pushu na `main`, nie czeka na testy, nie ma sekretu `FLY_API_TOKEN` ani `--ha=false`. → Task 1 |
| README | Brak, a repozytorium jest publiczne. → Task 5 |

**Priorytety.** Konieczne: Task 0, 3, 4, 7. Mocno zalecane: Task 1, 2, 5, 6. Gdy zabraknie czasu, tnij w kolejności: roadmapa (część Task 5), Task 6, Task 2.

**Harmonogram:** do 31.12 Task 0-2, do 4.01 Task 3-4, do 7.01 Task 5-6, zgłoszenie 8.01. Dwa dni zapasu.

## Global Constraints

- Każda nowa funkcja ma adnotacje typów; `uv run mypy .` zgłasza zero błędów przed każdym commitem.
- Nie zapisywać do `context/archive/`. Nie commitować `.env`, `db.sqlite3` ani `lessons/`.
- Nigdy nie wypychać gałęzi `backup/pre-rewrite` (ma `lessons/` w historii).
- Interfejs po angielsku, tylko Kraków, jedna maszyna Fly (`--ha=false`).
- Polecenia `fly` tworzące koszty: tylko po wyraźnej zgodzie właściciela.
- Praca na gałęzi `certification-readiness`, scalenie przez PR, żeby CI miało widoczny przebieg.
- Poza zakresem: Architect, Champion, FR-009, zaległe drobiazgi z `decisions-and-deployment.md` §4 (oprócz deployu bez CI).

## Review Focus

- Zalogowany użytkownik wpisuje adres edycji cudzego miejsca → 403, dane bez zmian (Task 2).
- Miejsce z importu ma `created_by = NULL` → nikt nie jest jego właścicielem (Task 2).
- Właściciel usuwa miejsce ocenione lub zapisane przez innych → odmowa, cudze oceny zostają (Task 2).
- Edycja z błędnymi współrzędnymi → formularz z błędem, zapisane miejsce bez zmian (Task 2).
- Filtry bez wyników → komunikat, pusta lista i brak znaczników na mapie (Task 4).

---

### Task 0: Potwierdzenie wymagań i gałąź robocza

Wymagania pochodzą z kopii pobranej 25 października. Lekcja 3.5 odsyła po szczegółowe warunki do posta w Circle, którego nie ma w repozytorium.

- [ ] **Step 1 (właściciel):** W kanale „Informacje i ogłoszenia [10X4]" sprawdź warunki zgłoszenia, link do formularza i termin 10.01.2027. Każdą różnicę dopisz do tabeli wyżej.
- [ ] **Step 2 (właściciel):** Zdecyduj o FR-014 (Task 2). To zmiana zakresu PRD: dziś edytować i usuwać może tylko admin.
- [ ] **Step 3:** `git switch -c certification-readiness`, potem commit już przygotowanych zmian w `AGENTS.md` i `decisions-and-deployment.md`: `docs: deployment runbook and decisions log`.

### Task 1: Działające CI i bezpieczny deploy

**Files:**
- Modify: `.github/workflows/ci.yml`
- Delete: `.github/workflows/deploy.yml`

**Interfaces:**
- Produces: job `test`; job `deploy` zależny od `test`. Task 4 dodaje job `e2e` i dopisuje go do `needs`.

- [ ] **Step 1: Odtwórz błąd.** Uruchom:
  ```bash
  DJANGO_SKIP_DOTENV=1 DJANGO_SECRET_KEY=ci DJANGO_ALLOWED_HOSTS=localhost uv run manage.py test
  ```
  Oczekiwane: FAILED, `301 != 200`.
- [ ] **Step 2: Popraw `ci.yml`.** Tylko krok testów dostaje `env: DJANGO_DEBUG: "1"`. Krok `check --deploy` zostaje bez tej zmiennej, bo ma sprawdzać ustawienia produkcyjne.
- [ ] **Step 3: Przenieś deploy do `ci.yml`** i usuń `deploy.yml`:
  ```yaml
  deploy:
    needs: [test]
    if: github.event_name == 'push' && github.ref == 'refs/heads/main' && vars.FLY_DEPLOY_ENABLED == 'true'
    runs-on: ubuntu-latest
    concurrency: deploy-group
    steps:
      - uses: actions/checkout@v4
      - uses: superfly/flyctl-actions/setup-flyctl@master
      - run: flyctl deploy --remote-only --ha=false
        env:
          FLY_API_TOKEN: ${{ secrets.FLY_API_TOKEN }}
  ```
  Bez zmiennej `FLY_DEPLOY_ENABLED` job jest pomijany, a nie czerwony.
- [ ] **Step 4: Sprawdź** polecenie z kroku 1 z dodanym `DJANGO_DEBUG=1`. Oczekiwane: `Ran 106 tests`, `OK`.
- [ ] **Step 5: Commit** `ci: run tests with debug settings and gate deploy on tests`. Wypchnij gałąź i otwórz PR.
- [ ] **Step 6: Sprawdź** `gh run list --branch certification-readiness`. Oczekiwane: CI `success`. Jeśli lista jest pusta, otwórz zakładkę Actions na GitHubie. Powód braku dotychczasowych uruchomień jest nieznany: Actions są włączone, a pliki workflow są na `main`.

### Task 2: Edycja i usuwanie własnego miejsca (FR-014)

**Files:**
- Modify: `places/models.py`, `places/views.py`, `places/urls.py`, `places/templates/places/detail.html`, `places/templates/places/submit.html`, `context/foundation/prd.md`
- Create: `places/templates/places/confirm_delete.html`
- Test: `places/tests/test_manage.py`

**Interfaces:**
- Consumes: `PlaceSubmissionForm` (bez zmian; pilnuje granic Krakowa).
- Produces:
  - `Place.is_owned_by(self, user_id: int | None) -> bool`; `False`, gdy `created_by_id` lub `user_id` to `None`
  - `Place.used_by_others(self) -> bool`; ocena lub zapis innego użytkownika niż `created_by`
  - `place_edit(request: HttpRequest, pk: int) -> HttpResponse`, `/places/<pk>/edit/`, nazwa `place-edit`
  - `place_delete(request: HttpRequest, pk: int) -> HttpResponse`, `/places/<pk>/delete/`, nazwa `place-delete`

**Reguły:** anonim → logowanie; nie-właściciel → 403; próg ocen nie dotyczy edycji; GET na delete pokazuje potwierdzenie, POST usuwa. Gdy `used_by_others()`, obie metody delete zwracają 409 z tekstem `Other people have rated or saved this place, so only an admin can remove it.`

- [ ] **Step 1: Napisz testy** w `places/tests/test_manage.py`:
  ```python
  from django.contrib.auth.models import User
  from django.test import TestCase

  from engagement.models import Rating, SavedPlace
  from places.models import Place


  class ManageOwnPlaceTests(TestCase):
      def setUp(self) -> None:
          self.owner = User.objects.create_user("owner", "owner@example.com")
          self.other = User.objects.create_user("other", "other@example.com")
          self.place = Place.objects.create(
              name="Old", address="Floriańska 1", latitude=50.064, longitude=19.94, created_by=self.owner)
          self.edit = f"/places/{self.place.pk}/edit/"
          self.delete = f"/places/{self.place.pk}/delete/"

      def payload(self, **over: str) -> dict[str, str]:
          return {"name": "New", "address": "Floriańska 2", "latitude": "50.065",
                  "longitude": "19.941", "instagram_url": "", **over}

      def test_owner_edits_place(self) -> None:
          self.client.force_login(self.owner)
          response = self.client.post(self.edit, self.payload())
          self.assertRedirects(response, f"/places/{self.place.pk}/")
          self.place.refresh_from_db()
          self.assertEqual((self.place.name, self.place.created_by), ("New", self.owner))

      def test_invalid_edit_keeps_saved_place(self) -> None:
          self.client.force_login(self.owner)
          response = self.client.post(self.edit, self.payload(latitude="52.23"))
          self.assertContains(response, "Place must be in Kraków.")
          self.place.refresh_from_db()
          self.assertEqual(self.place.name, "Old")

      def test_owner_deletes_after_confirmation(self) -> None:
          self.client.force_login(self.owner)
          self.assertEqual(self.client.get(self.delete).status_code, 200)
          self.assertTrue(Place.objects.filter(pk=self.place.pk).exists())
          self.assertRedirects(self.client.post(self.delete), "/")
          self.assertFalse(Place.objects.filter(pk=self.place.pk).exists())

      def test_non_owner_gets_403(self) -> None:
          self.client.force_login(self.other)
          self.assertEqual(self.client.post(self.edit, self.payload()).status_code, 403)
          self.assertEqual(self.client.post(self.delete).status_code, 403)
          self.place.refresh_from_db()
          self.assertEqual(self.place.name, "Old")

      def test_anonymous_goes_to_login(self) -> None:
          for url in (self.edit, self.delete):
              self.assertIn("/accounts/login/?next=", self.client.post(url)["Location"])

      def test_seeded_place_has_no_owner(self) -> None:
          Place.objects.filter(pk=self.place.pk).update(created_by=None)
          self.client.force_login(self.owner)
          self.assertEqual(self.client.get(self.edit).status_code, 403)

      def test_delete_refused_when_others_rated_or_saved(self) -> None:
          self.client.force_login(self.owner)
          rating = Rating.objects.create(user=self.other, place=self.place, value=5)
          self.assertEqual(self.client.post(self.delete).status_code, 409)
          rating.delete()
          SavedPlace.objects.create(user=self.other, place=self.place)
          self.assertEqual(self.client.post(self.delete).status_code, 409)
          self.assertTrue(Place.objects.filter(pk=self.place.pk).exists())

      def test_own_rating_does_not_block_delete(self) -> None:
          Rating.objects.create(user=self.owner, place=self.place, value=5)
          self.client.force_login(self.owner)
          self.assertEqual(self.client.post(self.delete).status_code, 302)

      def test_detail_links_only_for_owner(self) -> None:
          url = f"/places/{self.place.pk}/"
          self.client.force_login(self.other)
          self.assertNotContains(self.client.get(url), self.edit)
          self.client.force_login(self.owner)
          self.assertContains(self.client.get(url), self.edit)
          self.assertContains(self.client.get(url), self.delete)
  ```
- [ ] **Step 2: Uruchom** `uv run manage.py test places.tests.test_manage`. Oczekiwane: FAIL (404).
- [ ] **Step 3: Zaimplementuj** metody modelu, widoki i trasy według Interfaces. Metody modelu korzystają z relacji `ratings` i `saved_by`; import z `engagement` w `places/models.py` tworzyłby cykl.
- [ ] **Step 4: Szablony.** `submit.html` przyjmuje `heading` i `submit_label` (dodawanie: `Add a place` / `Publish`; edycja: `Edit place` / `Save changes`). Mapa stawia pinezkę, gdy pola współrzędnych są już wypełnione. `detail.html` dostaje `can_manage: bool` i linki `Edit`, `Delete`. `confirm_delete.html` ma przycisk `Delete permanently`.
- [ ] **Step 5: Zaktualizuj `prd.md`:** dodaj `FR-014: User can edit a place they submitted, and delete it while no other user has rated or saved it. Priority: must-have`, uzupełnij Access Control.
- [ ] **Step 6: Uruchom** `uv run manage.py test` i `uv run mypy .`. Oczekiwane: 115 testów OK, 0 błędów.
- [ ] **Step 7: Commit** `feat(places): owners can edit and delete their places`.

### Task 3: Plan testów (lekcja 3.1)

**Files:**
- Create: `context/foundation/test-plan.md`

**Interfaces:**
- Produces: ryzyko **R1**, do którego odwołuje się Task 4.

- [ ] **Step 1: Podejrzyj paczkę** (bez zapisu), a gdy raport wymienia skill, powtórz bez `--dry-run`:
  ```bash
  npx @przeprogramowani/10x-cli@latest get m3l1 --type skills --name 10x-test-plan --tool claude-code --lang pl --dry-run
  ```
  Jeśli CLI prosi o logowanie, robi to właściciel.
- [ ] **Step 2: Uruchom `/10x-test-plan`.** Odpowiedzi w wywiadzie są właściciela. Gdy skill jest niedostępny, napisz dokument ręcznie, odpowiadając na siedem pytań z sekcji „Artefakty po tej lekcji" w lekcji 3.1.
- [ ] **Step 3: Dopilnuj mapy ryzyk.** Musi zawierać co najmniej:

  | ID | Ryzyko z perspektywy użytkownika | Warstwa |
  |---|---|---|
  | R1 | Odwiedzający filtruje „otwarte teraz + wegańskie", a mapa pokazuje miejsca, które nie pasują, albo nic nie pokazuje | e2e |
  | R2 | Użytkownik zmienia lub usuwa cudze miejsce | integracyjna (Task 2) |
  | R3 | Nieaktualne godziny są pokazane jako „otwarte teraz" | jednostkowa (istnieje: `StaleHoursTests`) |
  | R4 | Złośliwa nazwa miejsca wykonuje skrypt u innych | integracyjna (istnieje: `test_detail_escapes_user_supplied_name`) |

  Stan testów opisz zgodnie z prawdą: testy Django istnieją, przeglądarkowych brak.
- [ ] **Step 4: Commit** `docs: risk-based test plan`.

### Task 4: Test E2E ryzyka R1 i ścieżki CRUD

**Files:**
- Create: `e2e/__init__.py`, `e2e/base.py`, `e2e/test_user_flows.py`
- Modify: `pyproject.toml`, `uv.lock`, `.github/workflows/ci.yml`, `AGENTS.md`, `context/foundation/test-plan.md`

**Interfaces:**
- Consumes: `place-edit`, `place-delete` i etykiety przycisków z Task 2; R1 z Task 3.
- Produces: `class BrowserTestCase(StaticLiveServerTestCase)` z atrybutem `self.page: Page`; tag Django `e2e`.

**Decyzje:** Playwright for Python zamiast TypeScript, bo korzysta z bazy testowej Django i nie dodaje Node. `greenlet` i `playwright` rozwiązują się dla tego środowiska (sprawdzone `uv pip install --dry-run`); uruchomienia przeglądarki jeszcze nie sprawdzono.

- [ ] **Step 1: Dodaj zależność:** `uv add --dev playwright`, potem `uv run playwright install chromium` (pobiera przeglądarkę; wymaga zgody właściciela).
- [ ] **Step 2: Napisz `e2e/base.py`.**
  - `setUpClass` ustawia `os.environ["DJANGO_ALLOW_ASYNC_UNSAFE"] = "true"` (synchroniczny Playwright działa w pętli asyncio, a Django blokuje wtedy ORM) i startuje Chromium; `tearDownClass` zamyka przeglądarkę i przywraca zmienną.
  - `setUp` tworzy nowy kontekst i stronę, blokuje `https://tile.openstreetmap.org/**`, żeby testy nie obciążały OSM.
  - `setUp` odtwarza trzy `FoodType` przez `get_or_create` (`sweet`/`Sweet breakfast`, `vegan`/`Vegan`, `vegetarian`/`Vegetarian`, jak w `0002_default_food_types.py`). Ta klasa czyści bazę po każdym teście, razem z danymi z migracji.
  - Leaflet ładuje się z unpkg, więc testy wymagają internetu.
- [ ] **Step 3: Napisz `e2e/test_user_flows.py`**, klasa `UserFlowTests(BrowserTestCase)` z `@tag("e2e")`:
  - `test_visitor_filters_map_and_opens_matching_place` (R1). Dane: `Vegan Open` i `Sweet Open` otwarte całą dobę (7 przedziałów `00:00`-`00:00`, `hours_verified_at` dzisiaj), `Vegan Closed` bez godzin.
    ```python
    self.page.goto(self.live_server_url)
    expect(self.page.locator("#results li")).to_have_count(3)
    self.page.get_by_label("Open now").check()
    self.page.get_by_label("Vegan", exact=True).check()
    expect(self.page.locator("#results li")).to_have_count(1)
    expect(self.page.locator(".leaflet-marker-icon")).to_have_count(1)
    self.page.locator("#results").get_by_role("link", name="Vegan Open").click()
    expect(self.page.get_by_role("heading", name="Vegan Open")).to_be_visible()
    expect(self.page.get_by_text("Open now", exact=True)).to_be_visible()
    ```
  - `test_no_match_shows_empty_state`. Dane: jedno miejsce `sweet`. Po zaznaczeniu `Vegan` widać `No places match these filters — try removing one.`, a `#results li` i `.leaflet-marker-icon` mają liczność 0.
  - `test_user_adds_edits_and_deletes_place`. Dane: użytkownik z hasłem i 3 ocenami w bazie. Przez interfejs: logowanie → `Add a place` → współrzędne `50.064`, `19.94` → `Publish` → nagłówek `My Cafe` → `Edit` → nazwa `My Cafe 2` → `Save changes` → nagłówek `My Cafe 2` → `Delete` → `Delete permanently` → na liście wyników nie ma `My Cafe 2`.
- [ ] **Step 4: Uruchom dwa razy** `DJANGO_DEBUG=1 uv run manage.py test --tag e2e`. Oczekiwane: `Ran 3 tests`, `OK` za każdym razem.
- [ ] **Step 5: Udowodnij, że test chroni R1.** Tymczasowo usuń warunek `food_types` z `search_places`. `test_visitor_filters_map_and_opens_matching_place` musi paść. Przywróć kod i potwierdź `git diff places/services.py` bez zmian.
- [ ] **Step 6: CI.** Job `test` używa `manage.py test --exclude-tag e2e`. Nowy, równoległy job `e2e` robi `uv sync --frozen`, `uv run playwright install --with-deps chromium`, `uv run manage.py test --tag e2e` z `DJANGO_DEBUG: "1"`. Zmień `needs` w `deploy` na `[test, e2e]`.
- [ ] **Step 7: Dokumentacja.** Komendy obu zestawów w `AGENTS.md`; w `test-plan.md` status R1 i krótki przepis na kolejny test e2e.
- [ ] **Step 8: Sprawdź** `uv run manage.py test` (118 testów), `uv run mypy .` i zielone CI na PR. **Commit** `test(e2e): cover map filtering and place management`.

### Task 5: Dokumenty fundamentów i README

**Files:**
- Create: `context/foundation/infrastructure.md`, `context/foundation/roadmap.md`, `README.md`
- Modify: `context/foundation/prd.md`, `AGENTS.md`

- [ ] **Step 1: `infrastructure.md`** na podstawie `decisions-and-deployment.md` §7: wybór Fly.io i powody, region `fra`, jedna maszyna i SQLite na wolumenie, sekrety (same nazwy), koszty, znane ryzyka, wycofanie wersji. Zaznacz, że dokument spisano po wdrożeniu. Szczegóły runbooka linkuj, nie kopiuj.
- [ ] **Step 2: `roadmap.md`.** Pobierz skill jak w Task 3 (`get m2l1`, `--name 10x-roadmap`) i uruchom `/10x-roadmap`; bez skilla napisz ręcznie. Gotowe FR oznacz jako zrobione z odwołaniem do commitów, a w kolejce umieść FR-009, kurację danych i drobiazgi z §4. Nie przedstawiaj roadmapy jako planu sprzed implementacji.
- [ ] **Step 3: `prd.md`:** `hard_deadline: 2027-01-10`; pytania otwarte 1, 3, 5, 7 i 12 zamknij decyzjami z `decisions-and-deployment.md` §2. Pozostałe zostaw otwarte.
- [ ] **Step 4: `AGENTS.md`:** termin 2027-01-10 i odnośniki do nowych dokumentów.
- [ ] **Step 5: `README.md`** po angielsku: cel, zrzut ekranu mapy, adres, uruchomienie lokalne (`uv sync`, `cp .env.example .env`, `migrate`, `import_places`, `runserver`), testy, link do `context/`, atrybucja OSM/ODbL. Dodaj sekcję „Try it": register → filter → rate 3 places → add a place → edit → delete.
- [ ] **Step 6: Sprawdź README** na świeżym klonie w katalogu tymczasowym. Oczekiwane: strona główna 200, `/api/places/` ma `"count": 34`.
- [ ] **Step 7: Commit** `docs: README, infrastructure and roadmap`. Scal PR po zielonym CI.

### Task 6: Publiczne wdrożenie

Każdy krok wymaga zgody właściciela, bo maszyna i wolumen kosztują.

- [ ] **Step 1 (właściciel):** `fly auth login` (sesja wygasła) i decyzja o adresie kontaktowym: `fly secrets set --app gdzienasniadanie DJANGO_CONTACT_EMAIL=...`. Adres będzie publiczny na `/privacy/`.
- [ ] **Step 2:** `fly deploy --app gdzienasniadanie --remote-only --ha=false`. `fly status` pokazuje jedną maszynę.
- [ ] **Step 3 (właściciel):** utwórz admina poleceniem `createsuperuser` z runbooka.
- [ ] **Step 4: Sprawdź:** `/privacy/` zwraca 200 i adres kontaktowy; `/api/places/` ma `count` 34 i `is_open` różne od `null`. Przy `null` godziny są starsze niż 90 dni i trzeba je zweryfikować.
- [ ] **Step 5:** Przejdź scenariusz „Try it" z README na telefonie i komputerze. Usuń dodane miejsce.
- [ ] **Step 6:** Zostaw aplikację włączoną co najmniej do 24.01.2027, bo sprawdzanie trwa 2 tygodnie od terminu.

Automatyczny deploy jest opcjonalny: sekret `FLY_API_TOKEN` i zmienna `FLY_DEPLOY_ENABLED=true`.

### Task 7: Zgłoszenie

- [ ] **Step 1:** Na świeżym `main` uruchom `uv run manage.py test`, `uv run mypy .` i sprawdź `gh run list --branch main --limit 1`. Wszystko zielone.
- [ ] **Step 2:** Przejdź tabelę wymagań i przy każdym wierszu wpisz link do dowodu.
- [ ] **Step 3:** Przygotuj opis: problem, logika biznesowa, zakres CRUD, ryzyko R1 i jego test, użyte skille, linki do repozytorium i aplikacji.
- [ ] **Step 4 (właściciel):** Wyślij formularz do 8.01.2027. Liczy się pierwsze zgłoszenie, więc zakres (sam Builder albo z dodatkowymi odznakami) wybierz przed wysłaniem.
- [ ] **Step 5 (właściciel):** Do 24.01.2027 sprawdzaj wiadomości na platformie. Brak sygnału oznacza zaliczenie.
