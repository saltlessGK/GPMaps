import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from '../lib/api'
import { useUser } from './useAuth'

export type Status = 'submitted' | 'under_review' | 'verified' | 'rejected'

export type Report = {
  id: number
  conflict_id: string
  place: string
  title: string
  body: string
  observed_on: string
  label: string
}
export type Change = { to_status: Status; reason: string; changed_at: string; moderator?: string }
export type OwnReport = Report & { status: Status; history: Change[] }
export type QueueReport = OwnReport & { reporter: string }

export type NewReport = {
  conflict_id: string
  place_id: string
  observed_on: string
  title: string
  body: string
}
export type Decision = {
  id: number
  expected_status: Status
  status: Status
  reason: string
  event_id?: string
}

type Conflict = { id: string; name: string }
type Place = { id: string; name: string }
type Event = { id: string; date: string; region: string }

// ---------- Choices for the forms ----------
export const useConflicts = () =>
  useQuery({ queryKey: ['conflicts'], queryFn: () => api<Conflict[]>('/conflicts') })

export const usePlaces = (conflictId: string) =>
  useQuery({
    queryKey: ['places', conflictId],
    queryFn: () => api<Place[]>(`/places?conflict_id=${conflictId}`),
    enabled: conflictId !== '',
  })

export const useConflictEvents = (conflictId: string) =>
  useQuery({
    queryKey: ['timeline', conflictId],
    queryFn: () => api<Event[]>(`/conflicts/${conflictId}/events`),
  })

// ---------- Lists of reports. Every key starts with "reports", so one call refreshes all ----------
export const usePublicReports = () =>
  useQuery({ queryKey: ['reports', 'public'], queryFn: () => api<Report[]>('/reports') })

export function useMyReports() {
  const { data: user } = useUser()
  return useQuery({
    queryKey: ['reports', 'mine', user?.id],
    queryFn: () => api<OwnReport[]>('/reports/mine'),
    enabled: !!user,
  })
}

export const useReviewQueue = (status: Status) =>
  useQuery({
    queryKey: ['reports', 'queue', status],
    queryFn: () => api<QueueReport[]>(`/moderation/reports?status=${status}`),
  })

// ---------- Actions ----------
export function useSubmitReport() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (report: NewReport) => api<OwnReport>('/reports', 'POST', report),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['reports'] }),
  })
}

export function useDecide() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, ...decision }: Decision) =>
      api<QueueReport>(`/reports/${id}/status`, 'PATCH', decision),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['reports'] }),
  })
}