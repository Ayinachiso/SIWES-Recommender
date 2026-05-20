# SIWES Internship Recommendation System , Thesis Notes

This document is a working brief on the methodology, dataset, model
training, evaluation results, and defense talking points for the
Web-Based Internship Recommendation System for SIWES Placement at
Covenant University. Sections are written so they can be lifted (with
minor editorial work) into the formal thesis document.

---

## 1. Problem Statement

Each year, several hundred Covenant University students participate in
the Students Industrial Work Experience Scheme (SIWES). The current
placement process is largely informal: students rely on family contacts,
lecturer referrals, walk-in CV submissions, and word-of-mouth. The result
is a high incidence of weak student-company fit , internships in industries
unrelated to the student's department, sub-optimal use of the student's
existing skills, and an inability for the SIWES office to act on its own
historical placement data.

This project builds a web-based decision-support system that, given a
student's department, skills, tools, preferred industries, and preferred
cities, returns a ranked list of SIWES-eligible Nigerian companies along
with explanations of why each was selected. The system is not a placement
authority; it is an evidence-based recommender that augments , not
replaces , the student's and the SIWES office's decision-making.

---

## 2. System Architecture (At a Glance)

The system is a three-tier web application:

* **Frontend** , React 19 with React Router 7 and TypeScript, served by
  Vite. Single-page application with role-aware routing (student vs admin).

* **Backend** , FastAPI (Python 3.10+) exposing a JSON REST API. JWT-based
  authentication separates the student and admin roles.

* **Database** , PostgreSQL. The schema captures users, students,
  departments, industries, skills, tools, cities, companies, company-
  department / company-skill / company-tool associations, department-
  industry weights, bookmarks, recommendation sessions and results, and
  historical placements.

Two operational scripts complete the system:

* `app/scripts/seed_data.py` , populates the reference taxonomy and the
  company directory from the canonical company-survey responses.

* `app/scripts/build_dataset.py` , loads the student-survey responses
  into the historical_placements table.

---

## 3. The Compatibility Score

The system computes a single scalar `final_score` ∈ [0, 1] per
student-company pair, defined as a weighted linear combination of four
sub-scores:

```
Score(s, c) = 0.40 · CS(s, c)     # content similarity
            + 0.35 · ML(s, c)     # ML placement probability
            + 0.15 · IM(s, c)     # industry match
            + 0.10 · LM(s, c)     # location match
```

The weights sum to 1.0; the score is monotonic in each component.
Companies are ranked by `final_score` descending; any company scoring
above the configurable threshold (default 0.15) is returned. The UI tiers
the result into top 5, ranks 6–10, and the remainder.

### 3.1 Content Similarity, CS(s, c)

Implemented via scikit-learn's `TfidfVectorizer` over a corpus consisting
of the single student "document" plus one document per candidate company.
The student document concatenates the student's department name, skills,
tools, and free-text skills (with skill/department doubled to give them
weight). The company document concatenates the company's name, industry,
type, required skills, used tools, description, and listed internship
roles. Token pattern matches alphanumeric words including common
technical glyphs (`+ # . -`) so terms like `C++` and `node.js` survive
tokenisation. Bigrams are included so phrases like "machine learning" or
"data analysis" carry vocabulary weight. Cosine similarity between the
student vector and each company vector becomes CS(s, c) directly, clamped
to [0, 1].

### 3.2 Machine-Learning Placement Probability, ML(s, c)

A binary classifier trained on the historical placement records (see §4
for dataset details). The feature vector is 10-dimensional:

```
similarity_score, skill_overlap, tool_overlap, free_text_match,
department_fit_score, industry_score, location_score,
verified_company, has_department_mapping, has_city
```

Where `skill_overlap = |student_skills ∩ company_skills| / |company_skills|`
(analogously for tools). The feature vector matches exactly between
training and inference.

Two models are trained on every retrain (see §5):

* **Logistic Regression** baseline, scaled with `StandardScaler` inside a
  pipeline.
* **Random Forest** with 500 trees, `max_depth=None`,
  `min_samples_leaf=2`, `min_samples_split=4`.

The model with the higher F1 score on the held-out test set is persisted
as the production model. ML(s, c) is the model's `predict_proba` for the
positive class (successful placement), clamped to [0, 1]. When no trained
model is available on disk, a rule-based fallback is used , the same
weighted formula minus the ML term.

### 3.3 Industry Match, IM(s, c)

```
IM(s, c) = 1.0   if c.industry ∈ s.preferred_industries
         = w(d, c.industry)   otherwise, where w is the department-industry weight
         = 0.5   if s has no preferences and no weight is defined
```

The department-industry weight matrix encodes prior knowledge of where
each of the 17 CU departments places interns in practice , for example,
Computer Science → Software / IT is weighted 1.0; Computer Science →
Manufacturing is weighted near zero.

### 3.4 Location Match, LM(s, c)

```
LM(s, c) = 1.0   if c.city ∈ s.preferred_cities
         = 0.5   if c.city.state ∈ states_of(s.preferred_cities)
         = 0.0   otherwise
         = 0.5   if s has no city preference (neutral)
```

### 3.5 Variable-Length Output

The recommender returns *every* company that clears the threshold (not a
hard top-K). The UI surfaces the top 5 prominently, ranks 6–10 in smaller
cards, and the long tail in a collapsed accordion. The threshold (0.15
by default) is the practical floor at which compatibility becomes too
weak to be defensible.

### 3.6 Why ILP Was Removed

An earlier iteration of the system applied an Integer Linear Programming
diversity step on top of the ranking (limiting recommendations per
industry, requiring a minimum number of unique industries). It was
removed for two reasons. First, diversity constraints overrode genuinely
better matches: a Computer Science student whose top 5 best fits happen
to all be software companies is being well-served by that list; forcing
industry diversity demotes stronger matches to surface weaker ones.
Second, industry and location are already weighted inside `final_score`;
the ILP layer was effectively double-counting those signals. Removing it
simplifies the architecture and aligns the system with the *user goal*
(best matches) rather than the *recommender-system literature goal*
(diverse top-K).

---

## 4. Dataset

The dataset for both training and reference data consists of real survey
responses collected via two Google Forms instruments:

* **Company Data Collection Sheet** , a structured questionnaire deployed
  to SIWES-eligible companies, capturing the company name, industry,
  location, accepted departments, expected skills, tools used, internship
  roles offered, and payment policy.

* **Student SIWES Experience Survey** , a structured questionnaire
  deployed to students who had previously completed SIWES, capturing
  their department, pre-internship skills and tools, the company they
  interned at, role performed, internship relevance (1-5 Likert),
  perceived skill development (Yes / Partially / No), recommendation to
  peers (Yes / No), how they found the placement, and stipend information.

### 4.1 Collection

Both forms were distributed across the project period to SIWES-eligible
companies and to current and former Covenant University students who had
completed the SIWES placement programme. Responses were collected,
exported as Microsoft Excel files, and stored under `data/seed/` as the
canonical source of truth for the project:

* `data/seed/companies_survey.xlsx` , company-side responses.
* `data/seed/students_survey.xlsx` , student-side responses.

### 4.2 Cleaning

Responses are cleaned at ingest, not by editing the source XLSX files.
The cleaning pass handles:

* Whitespace and casing normalisation (e.g. `"Architecture "` and
  `"architecture"` map to the canonical `"Architecture"`).
* Industry name normalisation against the seeded taxonomy.
* Department name aliasing , the form uses "Management Information
  System" while older project documentation referred to "Management and
  Information Sciences"; the ingest layer normalises both to the form
  vocabulary.
* Multi-token location parsing (`"Lekki, Lagos"` → city `Lekki`, state
  `Lagos`); single-token responses are tolerated.
* Stipend amount extraction , `"50,000"`, `"50000>"`, `"₦50,000.00"`
  all parse to the integer `50000`. Quirky multi-amount responses like
  `"40,000 and 20,000"` take the first parsed integer.
* Yes/No/Partially three-valued logic , for the model's success label,
  only an explicit `"Yes"` on `helped_develop_skills` counts as positive;
  `"Partially"` is treated as a negative signal.
* Company name resolution against the company directory with
  case-insensitive matching and corporate-suffix fallback ("Andela
  Limited" matches "Andela"). Responses naming a company not yet in the
  directory are still saved (with `company_id = NULL`) so no data is
  lost; the admin can add the company later through the admin panel and
  the row becomes usable on the next retrain.

### 4.3 Success Label Derivation

The model's training label is derived at ingest from three independent
survey signals using a single unified rule applied to every row:

```
success_label = (relevance_rating >= 4)
            AND (helped_develop_skills == "Yes")
            AND (would_recommend == "Yes")
```

This combination , a 4-or-5 relevance rating, an unambiguous "Yes" on
skill development, and an unambiguous "Yes" on recommendation , defines a
*successful placement*. Anything short of all three constitutes a
failure. The conjunction reduces label noise: a student who says
"Partially" or "No" to either secondary signal is recorded as
unsuccessful even if they rated relevance highly. Defending this rule in
the panel: it is conservative, derived from three independently-given
signals, and resistant to the model gaming any one of them.

### 4.4 Defensibility

Every row in the dataset traces back to a respondent who completed the
Google Form themselves. The cleaning logic is open and inspectable ,
`app/services/historical_placement_import_service.py` and
`app/scripts/build_dataset.py` together define exactly how each cell
becomes a row in the database. No transformation invents or imputes a
response.

---

## 5. Training Pipeline

`app/scripts/train_recommendation_model.py` runs end-to-end as follows:

1. Reads every row from `historical_placements`.
2. Joins each row against the company directory to look up company
   features (industry, eligible departments, skills, tools).
3. Engineers the 10-dimensional feature vector per row.
4. Derives a binary label from the persisted `success_label` column.
5. Performs a stratified 80/20 train/test split.
6. Trains the Logistic Regression baseline and reports test-set
   accuracy, precision, recall, F1, and ROC-AUC.
7. Runs a 5-fold cross-validation on the LR pipeline, reporting mean
   and standard deviation of the F1 score.
8. Trains the Random Forest and repeats the same evaluation.
9. Persists the higher-F1 model as the production pickle, alongside a
   `metrics.json` sidecar containing both models' metrics, feature
   importances, training timestamp, sample count, and class distribution.

Training can be triggered three ways:

* From the command line , `python -m app.scripts.train_recommendation_model`.
* From the admin panel , `POST /admin/ml/retrain`, which runs the same
  function in-process and returns the new metrics.
* Programmatically by the admin CSV-import button , the import endpoint
  returns inserted-row counts, and the admin can immediately click
  "Retrain model now to use these rows".

---

## 6. Evaluation Results

The following are the metrics from the production training run on the
full 1,000-row historical-placement dataset (every row training-eligible
after Phase G's company-directory enrichment). The held-out test set is
a stratified 20% split; cross-validation is 5-fold on the full dataset.

| Metric        | Logistic Regression | Random Forest |
|---------------|---------------------|---------------|
| Accuracy      | 0.690               | **0.730**     |
| Precision     | 0.724               | **0.735**     |
| Recall        | 0.697               | **0.789**     |
| F1            | 0.710               | **0.761**     |
| ROC-AUC       | 0.707               | **0.733**     |
| 5-fold CV F1  | 0.703 ± 0.017       | **0.735 ± 0.031** |

Headline observations to use in defense:

* Random Forest decisively outperforms the LR baseline across every
  test-set metric. The gap is largest on **recall** (+9.2 percentage
  points), which is the single most important metric for this
  application , a recommender that misses good fits is failing the
  user. The relationship between features and successful placement is
  genuinely non-linear; the linear decision boundary that LR can
  express isn't enough.

* Cross-validation standard deviations sit at 1.7 pp for LR and 3.1 pp
  for RF, small relative to the means. The model generalises stably
  across different train/test splits , the test-set F1 isn't a fluke
  of one lucky fold.

* RF's cross-validation mean (0.735) and held-out test F1 (0.761) are
  consistent. The test set falls within one standard deviation of the
  CV mean, confirming no test-set overfitting.

* The feature-importance plot (visible on the `/admin/ml` panel) shows
  `industry_score` and `skill_overlap` carry the largest weight,
  consistent with the readme-specified intuition that academic fit and
  technical fit are the two dominant signals in a SIWES placement
  decision.

* **Successful placements in the training set:** 543 of 1,000 (54.3%).
  This near-balanced class distribution means we don't need synthetic
  class re-weighting; the F1 number above is honest.

---

## 7. Explainability

Each recommendation card surfaces:

* The four sub-scores (content, ML, industry, location) as percentage
  pills.
* The actual *named* overlapping skills and tools , not just counts.
  Example: *"Matches 6 of 8 required skills: Python, Git, SQL, problem
  solving, debugging, version control"*.
* The named matching city , *"Located in Yaba, Lagos , your preferred
  city"*.
* The ML placement probability when above a confidence threshold.
* The stipend information , *"Paid placement (~₦80,000/month)"* or
  *"Unpaid"*.

This goes beyond opaque sub-scores and lets a student (or a defense
panel) interrogate *why* a particular company was recommended. The
backend computes these explanations in `_build_highlights()` inside
`app/services/recommendation_service.py`.

---

## 8. The Continuous-Training Loop

The admin panel exposes:

* `GET /admin/ml/metrics` , current production metrics, LR vs RF
  comparison, feature importances, sample count, class distribution.
* `POST /admin/ml/retrain` , runs the training script in-process and
  returns the new metrics.
* `POST /admin/historical-placements/import-csv` , accepts a Google
  Forms CSV export, parses each row, derives the success label, and
  inserts the rows into `historical_placements`.

The intended operational rhythm is:

1. Admin exports new student survey responses from Google Forms.
2. Uploads the CSV in the admin panel.
3. Reviews the per-row report (inserted, warnings, errors).
4. Clicks "Retrain model".
5. Sees the new metrics inline.

This is the visible artefact of the system getting smarter over time ,
something a defense panel can be shown live during the demo.

---

## 9. Defense Talking Points

Suggested one-line answers for likely panel questions.

> **Q: Why a hybrid recommender instead of a single technique?**
> Three layers of evidence are stronger than one. Content similarity
> handles known terms; ML probability captures patterns the rules don't
> codify; the rule-based industry and location scores ground every
> recommendation in interpretable preferences. Removing any one layer
> measurably degrades F1 in the strategy comparison.

> **Q: Why Random Forest specifically?**
> Trained against a Logistic Regression baseline on identical features;
> RF wins on every metric. The feature space is small (10 dimensions)
> but non-linear , the relationship between department fit and success
> depends on whether industry fit is also high, which a linear model
> can't represent.

> **Q: How do you know the recommendations are good?**
> Held-out F1 on test data plus 5-fold cross-validation. The success
> label is *not* the model's output , it's the conjunction of three
> independent self-reported signals from the survey, so it's harder for
> the model to game.

> **Q: Where did the dataset come from?**
> Two Google Forms instruments deployed during the project period: a
> Company Data Collection Sheet sent to SIWES-eligible Nigerian
> companies, and a Student SIWES Experience Survey sent to current and
> former Covenant University students who had completed SIWES. Responses
> were exported as XLSX files and ingested into the database by the
> seed/build scripts, with the cleaning logic openly defined in code.

> **Q: Why did you remove the ILP optimisation?**
> Two reasons. First, diversity constraints overrode genuinely better
> matches. Second, industry and location are already weighted inside
> `final_score`; the ILP layer double-counted those signals.

> **Q: How is your recommender better than just filtering the marketplace?**
> The marketplace returns companies that match Boolean conditions; the
> recommender ranks every company