import { STATUSES, type Application, type Status } from "../../api/endpoints";

export const POSITION_STEP = 1024;

export type Columns = Record<Status, Application[]>;

/** New position for a card placed between two neighbours (either may be absent). */
export function positionBetween(before: number | undefined, after: number | undefined): number {
  if (before === undefined && after === undefined) return POSITION_STEP;
  if (before === undefined) return (after as number) - POSITION_STEP;
  if (after === undefined) return before + POSITION_STEP;
  return (before + after) / 2;
}

export function groupByStatus(apps: Application[]): Columns {
  const columns = Object.fromEntries(STATUSES.map((s) => [s, [] as Application[]])) as Columns;
  for (const a of apps) columns[a.status].push(a);
  for (const s of STATUSES) {
    columns[s].sort((a, b) => a.position - b.position || a.id.localeCompare(b.id));
  }
  return columns;
}

export interface Drop {
  status: Status;
  position: number;
}

const isStatus = (id: string): id is Status => (STATUSES as string[]).includes(id);

/**
 * Work out where a dragged card lands. `overId` is the card (or empty column) it was
 * dropped on. Returns null when nothing would change.
 */
export function computeDrop(columns: Columns, activeId: string, overId: string): Drop | null {
  const all = STATUSES.flatMap((s) => columns[s]);
  const active = all.find((a) => a.id === activeId);
  if (!active || activeId === overId) return null;

  // Dropped on a column itself (e.g. empty, or below the last card): append.
  if (isStatus(overId)) {
    const rest = columns[overId].filter((a) => a.id !== activeId);
    return { status: overId, position: positionBetween(rest.at(-1)?.position, undefined) };
  }

  const over = all.find((a) => a.id === overId);
  if (!over) return null;
  const dest = columns[over.status];
  const overIdx = dest.findIndex((a) => a.id === overId);

  if (over.status === active.status) {
    // Same column: the card takes the over-card's slot, like arrayMove.
    const from = dest.findIndex((a) => a.id === activeId);
    const reordered = [...dest];
    reordered.splice(from, 1);
    reordered.splice(overIdx, 0, active);
    return {
      status: over.status,
      position: positionBetween(reordered[overIdx - 1]?.position, reordered[overIdx + 1]?.position),
    };
  }
  // Other column: insert just before the over-card.
  return {
    status: over.status,
    position: positionBetween(dest[overIdx - 1]?.position, dest[overIdx].position),
  };
}

/** Pure cache update used for the optimistic move. */
export function applyMove(apps: Application[], id: string, status: Status, position: number): Application[] {
  return apps.map((a) => (a.id === id ? { ...a, status, position } : a));
}
