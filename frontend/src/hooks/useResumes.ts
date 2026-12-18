import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { jdMatchApi, resumesApi } from "../api/endpoints";

export const resumesKey = ["resumes"] as const;

export const useResumes = () => useQuery({ queryKey: resumesKey, queryFn: resumesApi.list });

export function useCreateResume() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (v: { title: string; text: string }) => resumesApi.create(v.title, v.text),
    onSuccess: () => qc.invalidateQueries({ queryKey: resumesKey }),
  });
}

export function useDeleteResume() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: resumesApi.remove,
    onSuccess: () => qc.invalidateQueries({ queryKey: resumesKey }),
  });
}

export const useJdMatch = () =>
  useMutation({ mutationFn: (v: { resumeId: string; jd: string }) => jdMatchApi.match(v.resumeId, v.jd) });
