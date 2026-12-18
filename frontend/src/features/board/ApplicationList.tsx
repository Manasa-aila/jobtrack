import { useEffect, useState } from "react";
import { STATUSES, type SortKey, type Status } from "../../api/endpoints";
import { useApplications, useDeleteApplication } from "../../hooks/useApplications";
import { AddApplicationForm } from "./AddApplicationForm";
import { ReminderButton } from "./ReminderButton";

const PAGE_SIZE = 10;

export function ApplicationList() {
  const [status, setStatus] = useState<Status | "">("");
  const [search, setSearch] = useState("");
  const [q, setQ] = useState("");
  const [sort, setSort] = useState<SortKey>("-created_at");
  const [page, setPage] = useState(1);

  // Debounce typing so we don't query on every keystroke.
  useEffect(() => {
    const t = setTimeout(() => {
      setQ(search.trim());
      setPage(1);
    }, 300);
    return () => clearTimeout(t);
  }, [search]);

  const { data, isPending, isError, isFetching } = useApplications({
    status: status || undefined,
    q: q || undefined,
    sort,
    page,
    size: PAGE_SIZE,
  });
  const del = useDeleteApplication();

  const totalPages = data ? Math.max(1, Math.ceil(data.total / data.size)) : 1;

  return (
    <section>
      <AddApplicationForm />

      <div className="filters">
        <input type="search" placeholder="Search company or role…" value={search} onChange={(e) => setSearch(e.target.value)} />
        <select
          value={status}
          onChange={(e) => {
            setStatus(e.target.value as Status | "");
            setPage(1);
          }}
        >
          <option value="">All statuses</option>
          {STATUSES.map((s) => (
            <option key={s} value={s}>{s}</option>
          ))}
        </select>
        <select
          aria-label="Sort"
          value={sort}
          onChange={(e) => {
            setSort(e.target.value as SortKey);
            setPage(1);
          }}
        >
          <option value="-created_at">Newest first</option>
          <option value="created_at">Oldest first</option>
          <option value="company">Company A–Z</option>
          <option value="-company">Company Z–A</option>
          <option value="follow_up_on">Follow-up soonest</option>
        </select>
        {isFetching && <span className="muted">Updating…</span>}
      </div>

      {isPending && <p className="muted">Loading…</p>}
      {isError && <p className="error">Couldn't load applications.</p>}

      {data && (
        <>
          {data.items.length === 0 ? (
            <p className="muted">No applications found.</p>
          ) : (
            <table className="card">
              <thead>
                <tr><th>Company</th><th>Role</th><th>Status</th><th>Location</th><th>Follow-up</th><th /></tr>
              </thead>
              <tbody>
                {data.items.map((a) => (
                  <tr key={a.id}>
                    <td>{a.company}</td>
                    <td>{a.role}</td>
                    <td><span className={`badge ${a.status}`}>{a.status}</span></td>
                    <td>{a.location ?? "—"}</td>
                    <td><ReminderButton applicationId={a.id} label={`${a.company} – ${a.role}`} /></td>
                    <td>
                      <button
                        className="link danger"
                        disabled={del.isPending}
                        onClick={() => confirm(`Delete ${a.company} – ${a.role}?`) && del.mutate(a.id)}
                      >
                        Delete
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}

          <div className="pager">
            <button disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>Previous</button>
            <span>Page {data.page} of {totalPages} · {data.total} total</span>
            <button disabled={page >= totalPages} onClick={() => setPage((p) => p + 1)}>Next</button>
          </div>
        </>
      )}
    </section>
  );
}
