import { useDocuments } from "./queries";

export function useRecentDocuments() {
  const { data, isLoading } = useDocuments({ page: 1, page_size: 8, sort_by: "created_at", sort_desc: true });
  return {
    data: data?.items ?? [],
    isLoading,
  };
}
