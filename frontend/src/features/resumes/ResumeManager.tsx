import { useState, type FormEvent } from "react";
import { errorMessage } from "../../api/client";
import { useCreateResume, useDeleteResume, useResumes } from "../../hooks/useResumes";
import { useToast } from "../../components/Toast";

export function ResumeManager() {
  const { data: resumes, isLoading, isError } = useResumes();
  const create = useCreateResume();
  const remove = useDeleteResume();
  const toast = useToast();
  const [title, setTitle] = useState("");
  const [text, setText] = useState("");

  const submit = (e: FormEvent) => {
    e.preventDefault();
    create.mutate(
      { title: title.trim(), text },
      {
        onSuccess: () => {
          setTitle("");
          setText("");
        },
        onError: (err) => toast.error(errorMessage(err)),
      },
    );
  };

  return (
    <div className="resume-layout">
      <form className="card form-stack" onSubmit={submit}>
        <h2>Add a resume</h2>
        <label>
          Title
          <input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="e.g. Backend CV" required maxLength={200} />
        </label>
        <label>
          Resume text
          <textarea value={text} onChange={(e) => setText(e.target.value)} rows={10} required placeholder="Paste the plain text of your resume" />
        </label>
        <button type="submit" disabled={create.isPending || !title.trim() || !text.trim()}>
          {create.isPending ? "Saving…" : "Save resume"}
        </button>
      </form>

      <section className="card">
        <h2>Your resumes</h2>
        {isLoading && <p className="muted">Loading…</p>}
        {isError && <p className="error">Could not load resumes.</p>}
        {resumes?.length === 0 && <p className="muted">No resumes yet. Add one to use JD match.</p>}
        <ul className="plain-list">
          {resumes?.map((r) => (
            <li key={r.id}>
              <div>
                <strong>{r.title}</strong>
                <div className="muted">{r.text_content.length.toLocaleString()} characters</div>
              </div>
              <button
                type="button"
                className="link"
                aria-label={`Delete ${r.title}`}
                disabled={remove.isPending}
                onClick={() => remove.mutate(r.id, { onError: (err) => toast.error(errorMessage(err)) })}
              >
                Delete
              </button>
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}
