import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api, ApiError } from '../lib/api'

export type User = {
  id: number
  email: string
  display_name: string
  role: 'registered' | 'moderator'
}

export type Account = { email: string; password: string; display_name?: string }

// The logged-in user, or null for a visitor. Every page shares the same result.
export function useUser() {
  return useQuery({
    queryKey: ['me'],
    queryFn: async () => {
      try {
        return await api<User>('/auth/me')
      } catch (error) {
        if (error instanceof ApiError && error.status === 401) return null
        throw error
      }
    },
    staleTime: 5 * 60 * 1000,
  })
}

// Creates the account first when a name is given, then logs in.
export function useLogin() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (account: Account) => {
      if (account.display_name) await api<User>('/auth/register', 'POST', account)
      return api<User>('/auth/login', 'POST', account)
    },
    onSuccess: (user) => queryClient.setQueryData(['me'], user),
  })
}

export function useLogout() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: () => api<null>('/auth/logout', 'POST'),
    onSuccess: () => queryClient.setQueryData(['me'], null),
  })
}