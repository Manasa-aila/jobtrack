import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { errorMessage } from "../api/client";
import { applicationsApi, type Application, type Status } from "../api/endpoints";
import { useToast } from "../components/Toast";
import { applyMove } from "../features/board/positions";
import { applicationsKey } from "./useApplications";

export const boardKey = [...applicationsKey, "board"] as const;

export function useBoardApplications() {
  return useQuery({ queryKey: boardKey, queryFn: applicationsApi.listAll });
}

interface MoveVars {
  id: string;
  status: Status;
  position: number;
}

/** Optimistic: the card moves instantly; if the API call fails we roll back and toast. */
export function useMoveApplication() {
  const qc = useQueryClient();
  const toast = useToast();
  return useMutation({
    mutationFn: ({ id, status, position }: MoveVars) => applicationsApi.move(id, status, position),
    onMutate: async ({ id, status, position }) => {
      await qc.cancelQueries({ queryKey: boardKey });
      const previous = qc.getQueryData<Application[]>(boardKey);
      qc.setQueryData<Application[]>(boardKey, (old) => old && applyMove(old, id, status, position));
      return { previous };
    },
    onError: (err, _vars, ctx) => {
      if (ctx?.previous) qc.setQueryData(boardKey, ctx.previous);
      toast.error(`Couldn't move card: ${errorMessage(err, "please try again")}`);
    },
    // Reconcile with the server either way (it may have renumbered the column).
    onSettled: () => qc.invalidateQueries({ queryKey: boardKey }),
  });
}
