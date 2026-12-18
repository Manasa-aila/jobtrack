import { useState, type FormEvent } from "react";
import { errorMessage } from "../../api/client";
import { STATUSES, type Status } from "../../api/endpoints";
import { useCreateApplication } from "../../hooks/useApplications";

export function AddApplicationForm() {
  const create = useCreateApplication();
  const [company, setCompany] = useState("");
  const [role, setRole] = useState("");
  const [status, setStatus] = useState<Status>("wishlist");

  function onSubmit(e: FormEvent) {
    e.preventDefault();
    create.mutate(
      { company: company.trim(), role: role.trim(), status },
      {
        onSuccess: () => {
          setCompany("");
          setRole("");
        },
      },
    );
  }

  return (
    <form className="card add-form" onSubmit={onSubmit}>
      <input placeholder="Company" required maxLength={200} value={company} onChange={(e) => setCompany(e.target.value)} />
      <input placeholder="Role" required maxLength={200} value={role} onChange={(e) => setRole(e.target.value)} />
      <select value={status} onChange={(e) => setStatus(e.target.value as Status)}>
        {STATUSES.map((s) => (
          <option key={s} value={s}>{s}</option>
        ))}
      </select>
      <button className="primary" disabled={create.isPending}>Add</button>
      {create.isError && <p className="error" role="alert">{errorMessage(create.error)}</p>}
    </form>
  );
}
