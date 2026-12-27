-- Every derived row traces back to one source file, one source commit and one parser version.
PRAGMA foreign_keys = ON;
CREATE TABLE collection (id TEXT PRIMARY KEY, name TEXT, source_repo TEXT, source_commit TEXT, parser_version TEXT, license TEXT, attribution TEXT);
CREATE TABLE source_file (path TEXT PRIMARY KEY, sha256 TEXT NOT NULL, kind TEXT, status TEXT CHECK(status IN ('processed','excluded','unresolved')), reason TEXT, interview_id TEXT, chars INTEGER);
CREATE TABLE interview (id TEXT PRIMARY KEY, collection_id TEXT REFERENCES collection(id), slug TEXT UNIQUE, name TEXT, type TEXT, page_url TEXT, source_path TEXT REFERENCES source_file(path), duplicate_of TEXT);
CREATE TABLE recording (id TEXT PRIMARY KEY, interview_id TEXT REFERENCES interview(id), position INTEGER, video_url TEXT, caption TEXT, interviewers TEXT, year INTEGER, length TEXT, published_words INTEGER, has_transcript INTEGER);
CREATE TABLE person (id INTEGER PRIMARY KEY, name TEXT UNIQUE);
CREATE TABLE interview_person (interview_id TEXT, person_id INTEGER, role TEXT, PRIMARY KEY (interview_id, person_id, role));
CREATE TABLE speaker (id INTEGER PRIMARY KEY, interview_id TEXT REFERENCES interview(id), original_label TEXT, person_id INTEGER REFERENCES person(id),
  role TEXT CHECK(role IN ('interviewee','interviewer','panelist','other','unresolved')), method TEXT, uncertain INTEGER, reviewed_label TEXT, reviewed_by TEXT, UNIQUE(interview_id, original_label));
CREATE TABLE turn (id TEXT PRIMARY KEY, interview_id TEXT REFERENCES interview(id), recording_id TEXT REFERENCES recording(id), ord INTEGER, speaker_id INTEGER REFERENCES speaker(id),
  label_form TEXT, start INTEGER, text_start INTEGER, text_end INTEGER, text TEXT NOT NULL, words INTEGER, section TEXT CHECK(section IN ('talk','interviewer_recital','award_citation')) DEFAULT 'talk', UNIQUE(interview_id, ord));
CREATE TABLE segment (interview_id TEXT, seq INTEGER, kind TEXT, start INTEGER, end INTEGER, PRIMARY KEY (interview_id, seq));
CREATE TABLE flag (id TEXT PRIMARY KEY, turn_id TEXT REFERENCES turn(id), type TEXT, priority INTEGER, detail TEXT, evidence TEXT, rule TEXT, decision TEXT, decided_by TEXT, decided_at TEXT);
CREATE INDEX flag_turn ON flag(turn_id);
CREATE INDEX turn_interview ON turn(interview_id, ord);
-- Answers the lead approved after a class review. The printed label and text stay as they are.
CREATE TABLE review_decision (turn_id TEXT REFERENCES turn(id), task TEXT, decision TEXT, role TEXT, assignment TEXT, approved_by TEXT, approved_on TEXT, PRIMARY KEY (turn_id, task));
CREATE VIEW turn_speaker AS SELECT t.id AS turn_id, s.original_label AS printed_label, coalesce(d.decision, p.name) AS person, coalesce(d.role, s.role) AS role, d.turn_id IS NOT NULL AS reviewed
  FROM turn t JOIN speaker s ON s.id=t.speaker_id LEFT JOIN person p ON p.id=s.person_id LEFT JOIN review_decision d ON d.turn_id=t.id AND d.task='speaker';
-- Filled in later phases. Declared now so IDs and history rules are fixed from the start.
CREATE TABLE run (id TEXT PRIMARY KEY, kind TEXT, model TEXT, model_digest TEXT, prompt_version TEXT, settings TEXT, source_commit TEXT, started_at TEXT, finished_at TEXT, eligible_units INTEGER);
CREATE TABLE codebook (id TEXT, version INTEGER, title TEXT, frozen_at TEXT, PRIMARY KEY (id, version));
CREATE TABLE code (id TEXT, codebook_id TEXT, codebook_version INTEGER, name TEXT, kind TEXT CHECK(kind IN ('manifest','latent')), definition TEXT, include_rule TEXT, exclude_rule TEXT, examples TEXT, PRIMARY KEY (id, codebook_id, codebook_version));
CREATE TABLE coder (id TEXT PRIMARY KEY, kind TEXT CHECK(kind IN ('human','ai')));
CREATE TABLE assignment (id TEXT PRIMARY KEY, coder_id TEXT REFERENCES coder(id), codebook_id TEXT, codebook_version INTEGER, turn_ids TEXT, sent_at TEXT, returned_at TEXT);
CREATE TABLE coding (id TEXT PRIMARY KEY, turn_id TEXT REFERENCES turn(id), code_id TEXT, codebook_id TEXT, codebook_version INTEGER, coder_id TEXT REFERENCES coder(id), run_id TEXT REFERENCES run(id),
  value TEXT CHECK(value IN ('present','absent','uncertain','failed','not_processed')), span_start INTEGER, span_end INTEGER, rationale TEXT, created_at TEXT, supersedes TEXT REFERENCES coding(id));
CREATE TABLE adjudication (id TEXT PRIMARY KEY, turn_id TEXT, code_id TEXT, codebook_id TEXT, codebook_version INTEGER, value TEXT, decided_by TEXT, reason TEXT, created_at TEXT, supersedes TEXT);
