import { useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { errorMessage } from "../../api/client";
import type { KeywordHit, RoleHit } from "../../api/endpoints";
import { useJdMatch, useResumes } from "../../hooks/useResumes";

const STRONG_WEIGHT = 3; // known skills start at 3, so this separates skills from plain words

function Keywords({ title, items, mark, empty }: { title: string; items: KeywordHit[]; mark: string; empty: string }) {
  return (
    <section className="card">
      <h2>{title} ({items.length})</h2>
      {items.length === 0 ? (
        <p className="muted">{empty}</p>
      ) : (
        <ul className="chips">
          {items.map((k) => (
            <li
              key={k.keyword}
              className={k.weight >= STRONG_WEIGHT ? "chip-strong" : undefined}
              title={`Weight ${k.weight} (used ${k.count}× in the job description)`}
            >
              <span aria-hidden="true">{mark}</span> {k.keyword}
              <span className="chip-weight" aria-label={`weight ${k.weight}`}>×{k.weight}</span>
            </li>
          ))}
        </ul>
      )}
      <p className="muted chip-legend">Sorted by importance. Bold terms are known skills; ×N is the weight.</p>
    </section>
  );
}

function Roles({ items }: { items: RoleHit[] }) {
  if (items.length === 0) return null;
  return (
    <section className="card">
      <h2>Role words</h2>
      <ul className="chips">
        {items.map((r) => (
          <li key={r.keyword} title="Role words are not scored">
            <span aria-hidden="true">{r.matched ? "✓" : "✗"}</span> {r.keyword}
            <span className="sr-only">{r.matched ? " (in your resume)" : " (not in your resume)"}</span>
          </li>
        ))}
      </ul>
      <p className="muted chip-legend">Every posting has these, so they are shown for reference and left out of the score.</p>
    </section>
  );
}

export function JdMatch() {
  const { data: resumes, isLoading } = useResumes();
  const match = useJdMatch();
  const [chosen, setChosen] = useState("");
  const [jd, setJd] = useState("");
  const resumeId = chosen || resumes?.[0]?.id || "";

  if (isLoading) return <p className="muted">Loading…</p>;
  if (!resumes?.length) {
    return (
      <p className="card">
        You need a resume first. <Link to="/resumes">Add one</Link> and come back.
      </p>
    );
  }

  const submit = (e: FormEvent) => {
    e.preventDefault();
    match.mutate({ resumeId, jd });
  };
  const result = match.data;

  return (
    <div className="jd-layout">
      <form className="card form-stack" onSubmit={submit}>
        <label>
          Resume
          <select value={resumeId} onChange={(e) => setChosen(e.target.value)}>
            {resumes.map((r) => (
              <option key={r.id} value={r.id}>{r.title}</option>
            ))}
          </select>
        </label>
        <label>
          Job description
          <textarea value={jd} onChange={(e) => setJd(e.target.value)} rows={12} required placeholder="Paste the job description" />
        </label>
        <button type="submit" disabled={match.isPending || !jd.trim()}>
          {match.isPending ? "Scoring…" : "Check match"}
        </button>
        {match.isError && <p className="error">{errorMessage(match.error)}</p>}
      </form>

      {result && (
        <div className="jd-results" aria-live="polite">
          <section className="card stat-tile">
            <div className="stat-label">Keyword coverage</div>
            <div className="stat-value">{result.score}%</div>
            <div className="meter" role="img" aria-label={`${result.score} percent of the job's keywords are in your resume`}>
              <div className="meter-fill" style={{ width: `${result.score}%` }} />
            </div>
            <div className="stat-hint">Share of the job description's skills and key terms (weighted by importance) found in your resume.</div>
          </section>
          <Keywords title="Missing" items={result.missing} mark="✗" empty="Nothing missing. Your resume covers every key term." />
          <Keywords title="Matched" items={result.matched} mark="✓" empty="No key terms matched." />
          <Roles items={result.roles} />
        </div>
      )}
    </div>
  );
}
