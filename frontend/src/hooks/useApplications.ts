import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { applicationsApi, type ApplicationCreate, type ListParams } from "../api/endpoints";

export const applicationsKey = ["applications"] as const;

export function useApplications(params: ListParams) {
  return useQuery({
    queryKey: [...applicationsKey, params],
    queryFn: () => applicationsApi.list(params),
    placeholderData: keepPreviousData, // no flicker while paging/searching
  });
}

export function useCreateApplication() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: ApplicationCreate) => applicationsApi.create(body),
    onSuccess: () => qc.invalidateQueries({ queryKey: applicationsKey }),
  });
}

export function useDeleteApplication() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => applicationsApi.remove(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: applicationsKey }),
  });
}
