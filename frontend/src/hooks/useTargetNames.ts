import { useEffect, useState } from 'react'
import { api } from '../services/api'
import { useAuthStore } from '../stores/authStore'
import type { PrepProgram } from '../types'

export function useTargetNames(program?: PrepProgram | null) {
  const profile = useAuthStore((state) => state.profile)
  const [companyName, setCompanyName] = useState<string | null>(null)
  const [roleName, setRoleName] = useState<string | null>(null)

  const companyId = program?.company_id || profile?.target_company || null
  const roleId = program?.role_id || profile?.target_role || null

  useEffect(() => {
    setCompanyName(null)
    setRoleName(null)
    if (!companyId) return

    let cancelled = false
    const load = async () => {
      try {
        const [company, roles] = await Promise.all([
          api.getCompany(companyId),
          roleId ? api.getCompanyRoles(companyId) : [],
        ])
        if (cancelled) return

        const cName = company.name
        const rName = roleId ? roles.find((role) => role.id === roleId)?.title || null : null

        setCompanyName(cName)
        setRoleName(rName)
      } catch {
        // Target name resolution is best-effort; the UI falls back gracefully.
      }
    }

    load()
    return () => {
      cancelled = true
    }
  }, [companyId, roleId])

  return { companyName, roleName }
}
