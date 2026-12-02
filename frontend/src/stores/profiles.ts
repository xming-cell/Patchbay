import { defineStore } from 'pinia'
import { computed, ref } from 'vue'

import { ApiError } from '../api/client'
import {
  createProfile,
  deleteProfile,
  importCcSwitch,
  listProfiles,
  previewCcSwitchImport,
  runDoctor,
  updateProfile,
  type CcSwitchImportResult,
  type CcSwitchImportSelection,
  type CcSwitchPreview,
  type DoctorReport,
  type Profile,
  type ProfileCreatePayload,
  type ProfileUpdatePayload,
} from '../api/profiles'

export type DoctorState = 'untested' | 'running' | 'pass' | 'fail'

function messageOf(error: unknown): string {
  if (error instanceof ApiError) {
    return error.message
  }
  return error instanceof Error ? error.message : '未知错误'
}

export const useProfilesStore = defineStore('profiles', () => {
  const profiles = ref<Profile[]>([])
  const loading = ref(false)
  const error = ref<string | null>(null)
  const unauthorized = ref(false)
  const reports = ref<Record<string, DoctorReport>>({})
  const running = ref<Record<string, boolean>>({})
  const preview = ref<CcSwitchPreview | null>(null)
  const previewing = ref(false)
  const importing = ref(false)
  const importResult = ref<CcSwitchImportResult | null>(null)

  const defaultProfile = computed<Profile | null>(
    () => profiles.value.find((profile) => profile.is_default) ?? null,
  )

  function applyError(reason: unknown): void {
    error.value = messageOf(reason)
    unauthorized.value = reason instanceof ApiError && reason.status === 401
  }

  function clearError(): void {
    error.value = null
    unauthorized.value = false
  }

  function upsertProfile(profile: Profile): void {
    if (profile.is_default) {
      profiles.value = profiles.value.map((item) =>
        item.id === profile.id ? item : { ...item, is_default: false },
      )
    }
    const index = profiles.value.findIndex((item) => item.id === profile.id)
    if (index >= 0) {
      profiles.value[index] = profile
    } else {
      profiles.value.push(profile)
    }
  }

  async function load(): Promise<void> {
    loading.value = true
    clearError()
    try {
      profiles.value = await listProfiles()
    } catch (reason) {
      applyError(reason)
    } finally {
      loading.value = false
    }
  }

  async function create(payload: ProfileCreatePayload): Promise<Profile | null> {
    clearError()
    try {
      const created = await createProfile(payload)
      upsertProfile(created)
      return created
    } catch (reason) {
      applyError(reason)
      return null
    }
  }

  async function update(id: string, payload: ProfileUpdatePayload): Promise<Profile | null> {
    clearError()
    try {
      const updated = await updateProfile(id, payload)
      upsertProfile(updated)
      return updated
    } catch (reason) {
      applyError(reason)
      return null
    }
  }

  async function remove(id: string): Promise<boolean> {
    clearError()
    try {
      await deleteProfile(id)
      profiles.value = profiles.value.filter((profile) => profile.id !== id)
      delete reports.value[id]
      return true
    } catch (reason) {
      applyError(reason)
      return false
    }
  }

  async function setDefault(id: string): Promise<Profile | null> {
    return update(id, { is_default: true })
  }

  async function loadPreview(): Promise<CcSwitchPreview | null> {
    previewing.value = true
    clearError()
    try {
      preview.value = await previewCcSwitchImport()
      return preview.value
    } catch (reason) {
      applyError(reason)
      return null
    } finally {
      previewing.value = false
    }
  }

  function closePreview(): void {
    preview.value = null
    importResult.value = null
  }

  async function importSelected(
    selections: CcSwitchImportSelection[],
  ): Promise<CcSwitchImportResult | null> {
    importing.value = true
    clearError()
    try {
      const result = await importCcSwitch(selections)
      importResult.value = result
      result.created.forEach(upsertProfile)
      preview.value = null
      return result
    } catch (reason) {
      applyError(reason)
      return null
    } finally {
      importing.value = false
    }
  }

  async function runTest(id: string): Promise<DoctorReport | null> {
    if (running.value[id]) {
      return null
    }
    running.value[id] = true
    clearError()
    try {
      const report = await runDoctor(id)
      reports.value[id] = report
      return report
    } catch (reason) {
      applyError(reason)
      delete reports.value[id]
      return null
    } finally {
      running.value[id] = false
    }
  }

  function doctorState(id: string): DoctorState {
    if (running.value[id]) {
      return 'running'
    }
    const report = reports.value[id]
    if (!report) {
      return 'untested'
    }
    return report.overall === 'pass' ? 'pass' : 'fail'
  }

  function doctorDetail(id: string): string {
    const report = reports.value[id]
    if (!report) {
      return ''
    }
    if (report.error) {
      return report.error.message
    }
    if (report.overall === 'pass') {
      return report.checks.length + ' 项探测通过'
    }
    const failed = report.checks.find((check) => check.status === 'fail')
    return failed?.detail ?? failed?.name ?? '有探测未通过'
  }

  return {
    profiles,
    loading,
    error,
    unauthorized,
    reports,
    running,
    preview,
    previewing,
    importing,
    importResult,
    defaultProfile,
    load,
    create,
    update,
    remove,
    setDefault,
    loadPreview,
    closePreview,
    importSelected,
    runTest,
    doctorState,
    doctorDetail,
  }
})
