import { useMutation } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import { errorMessage } from "../../api/client";
import { remindersApi } from "../../api/endpoints";

/** Local "YYYY-MM-DDTHH:mm" for <input type="datetime-local">, `minutes` from now. */
function localInputValue(minutes: number): string {
  const d = new Date(Date.now() + minutes * 60_000);
  d.setMinutes(d.getMinutes() - d.getTimezoneOffset());
  return d.toISOString().slice(0, 16);
}

export function ReminderButton({ applicationId, label }: { applicationId: string; label: string }) {
  const [open, setOpen] = useState(false);
  const [when, setWhen] = useState(() => localInputValue(24 * 60));
  const create = useMutation({
    mutationFn: (date: Date) => remindersApi.create(applicationId, date),
    onSuccess: () => setOpen(false),
  });

  function onSubmit(e: FormEvent) {
    e.preventDefault();
    create.mutate(new Date(when)); // datetime-local is local time; the API stores UTC
  }

  if (!open) {
    return (
      <>
        <button className="link" onClick={() => { create.reset(); setOpen(true); }}>Remind me</button>
        {create.isSuccess && <span className="muted"> ✓ Set for {new Date(create.data.remind_at).toLocaleString()}</span>}
      </>
    );
  }
  return (
    <form className="reminder-form" onSubmit={onSubmit} aria-label={`Set reminder for ${label}`}>
      <input type="datetime-local" required min={localInputValue(1)} value={when} onChange={(e) => setWhen(e.target.value)} />
      <button className="primary" disabled={create.isPending}>Set</button>
      <button type="button" className="link" onClick={() => setOpen(false)}>Cancel</button>
      {create.isError && <span className="error" role="alert">{errorMessage(create.error)}</span>}
    </form>
  );
}
