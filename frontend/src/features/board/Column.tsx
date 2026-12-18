import { useDroppable } from "@dnd-kit/core";
import { SortableContext, verticalListSortingStrategy } from "@dnd-kit/sortable";
import type { Application, Status } from "../../api/endpoints";
import { ApplicationCard } from "./ApplicationCard";

export function Column({
  status,
  apps,
  onDelete,
}: {
  status: Status;
  apps: Application[];
  onDelete: (a: Application) => void;
}) {
  // The column is itself a drop target so empty columns (and the area under the cards) work.
  const { setNodeRef, isOver } = useDroppable({ id: status });
  return (
    <section className={`column${isOver ? " over" : ""}`} aria-label={`${status} column`}>
      <h2>
        <span className={`badge ${status}`}>{status}</span>
        <span className="count">{apps.length}</span>
      </h2>
      <SortableContext items={apps.map((a) => a.id)} strategy={verticalListSortingStrategy}>
        <div ref={setNodeRef} className="column-body">
          {apps.map((a) => (
            <ApplicationCard key={a.id} app={a} onDelete={() => onDelete(a)} />
          ))}
          {apps.length === 0 && <p className="empty-hint">Drop a card here</p>}
        </div>
      </SortableContext>
    </section>
  );
}
