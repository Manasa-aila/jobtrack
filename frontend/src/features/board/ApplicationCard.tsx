import { useSortable } from "@dnd-kit/sortable";
import { CSS } from "@dnd-kit/utilities";
import type { Application } from "../../api/endpoints";

export function CardBody({ app, onDelete }: { app: Application; onDelete?: () => void }) {
  return (
    <>
      <div className="card-title">{app.company}</div>
      <div className="card-sub">{app.role}</div>
      {app.location && <div className="card-meta">{app.location}</div>}
      {onDelete && (
        <button
          type="button"
          className="card-delete"
          aria-label={`Delete ${app.company}`}
          // Keep the drag sensors from treating a click on this button as a drag start.
          onPointerDown={(e) => e.stopPropagation()}
          onKeyDown={(e) => e.stopPropagation()}
          onClick={onDelete}
        >
          ×
        </button>
      )}
    </>
  );
}

export function ApplicationCard({ app, onDelete }: { app: Application; onDelete: () => void }) {
  const { attributes, listeners, setNodeRef, transform, transition, isDragging } = useSortable({ id: app.id });
  return (
    <div
      ref={setNodeRef}
      className={`kanban-card${isDragging ? " dragging" : ""}`}
      style={{ transform: CSS.Transform.toString(transform), transition }}
      {...attributes}
      {...listeners}
    >
      <CardBody app={app} onDelete={onDelete} />
    </div>
  );
}
