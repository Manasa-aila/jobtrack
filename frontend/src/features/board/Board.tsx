import {
  closestCorners,
  DndContext,
  DragOverlay,
  KeyboardSensor,
  PointerSensor,
  useSensor,
  useSensors,
  type DragEndEvent,
  type DragStartEvent,
} from "@dnd-kit/core";
import { sortableKeyboardCoordinates } from "@dnd-kit/sortable";
import { useMemo, useState } from "react";
import { STATUSES, type Application } from "../../api/endpoints";
import { useDeleteApplication } from "../../hooks/useApplications";
import { useBoardApplications, useMoveApplication } from "../../hooks/useBoard";
import { CardBody } from "./ApplicationCard";
import { Column } from "./Column";
import { computeDrop, groupByStatus } from "./positions";

export function Board() {
  const { data, isPending, isError, refetch } = useBoardApplications();
  const move = useMoveApplication();
  const del = useDeleteApplication();
  const [activeId, setActiveId] = useState<string | null>(null);

  const columns = useMemo(() => groupByStatus(data ?? []), [data]);
  const active = data?.find((a) => a.id === activeId) ?? null;

  const sensors = useSensors(
    // Small distance so a plain click on a card/button isn't a drag.
    useSensor(PointerSensor, { activationConstraint: { distance: 5 } }),
    useSensor(KeyboardSensor, { coordinateGetter: sortableKeyboardCoordinates }),
  );

  function onDragStart(e: DragStartEvent) {
    setActiveId(String(e.active.id));
  }

  function onDragEnd(e: DragEndEvent) {
    setActiveId(null);
    if (!e.over) return;
    const drop = computeDrop(columns, String(e.active.id), String(e.over.id));
    if (drop) move.mutate({ id: String(e.active.id), ...drop });
  }

  function onDelete(a: Application) {
    if (confirm(`Delete ${a.company} – ${a.role}?`)) del.mutate(a.id);
  }

  if (isError) {
    return (
      <p className="error">
        Couldn't load your board. <button className="link" onClick={() => void refetch()}>Retry</button>
      </p>
    );
  }

  if (isPending) {
    return (
      <div className="board" aria-busy="true">
        {STATUSES.map((s) => (
          <div key={s} className="column skeleton">
            <div className="sk-line" />
            <div className="sk-card" />
            <div className="sk-card" />
          </div>
        ))}
      </div>
    );
  }

  return (
    <>
      {data.length === 0 && (
        <p className="card empty">No applications yet. Add your first one above to start your board.</p>
      )}
      <DndContext
        sensors={sensors}
        collisionDetection={closestCorners}
        onDragStart={onDragStart}
        onDragEnd={onDragEnd}
        onDragCancel={() => setActiveId(null)}
      >
        <div className="board">
          {STATUSES.map((s) => (
            <Column key={s} status={s} apps={columns[s]} onDelete={onDelete} />
          ))}
        </div>
        <DragOverlay>
          {active ? (
            <div className="kanban-card overlay">
              <CardBody app={active} />
            </div>
          ) : null}
        </DragOverlay>
      </DndContext>
    </>
  );
}
