"use client";

// Shared MVP-JD-CORE workbench selection: which job / JD revision / JD
// analysis / confirmed profile revision / mapping set / gap analysis the
// user currently works on. Persisted in localStorage so a browser refresh
// restores the working context (the objects themselves are always re-read
// from the API; this only stores ids the user picked through the UI).

import { useCallback, useEffect, useState } from "react";

export type TabId =
  | "projects"
  | "repositories"
  | "snapshots"
  | "evidence"
  | "audits"
  | "contributions"
  | "dossier"
  | "job"
  | "profile"
  | "skills"
  | "mapping"
  | "gap"
  | "careerPack"
  | "resume";

export interface WorkbenchSelection {
  jobId: string | null;
  revisionId: string | null;
  analysisId: string | null;
  profileRevisionId: string | null;
  mappingSetId: string | null;
  gapAnalysisId: string | null;
  resumePackId: string | null;
}

export const EMPTY_SELECTION: WorkbenchSelection = {
  jobId: null,
  revisionId: null,
  analysisId: null,
  profileRevisionId: null,
  mappingSetId: null,
  gapAnalysisId: null,
  resumePackId: null,
};

const STORAGE_KEY = "acw.mvp.jd-core.selection.v1";

export type SelectionPatch = Partial<WorkbenchSelection>;

export function mergeSelection(
  current: WorkbenchSelection,
  patch: SelectionPatch,
): WorkbenchSelection {
  return { ...current, ...patch };
}

function readStored(): WorkbenchSelection {
  if (typeof window === "undefined") return EMPTY_SELECTION;
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (!raw) return EMPTY_SELECTION;
    const parsed = JSON.parse(raw) as Partial<WorkbenchSelection>;
    const pick = (value: unknown): string | null =>
      typeof value === "string" && value.length > 0 ? value : null;
    return {
      jobId: pick(parsed.jobId),
      revisionId: pick(parsed.revisionId),
      analysisId: pick(parsed.analysisId),
      profileRevisionId: pick(parsed.profileRevisionId),
      mappingSetId: pick(parsed.mappingSetId),
      gapAnalysisId: pick(parsed.gapAnalysisId),
      resumePackId: pick(parsed.resumePackId),
    };
  } catch {
    return EMPTY_SELECTION;
  }
}

export function useWorkbenchSelection(): {
  selection: WorkbenchSelection;
  hydrated: boolean;
  updateSelection: (patch: SelectionPatch) => void;
} {
  const [selection, setSelection] = useState<WorkbenchSelection>(EMPTY_SELECTION);
  const [hydrated, setHydrated] = useState(false);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      setSelection(readStored());
      setHydrated(true);
    }, 0);
    return () => window.clearTimeout(timer);
  }, []);

  const updateSelection = useCallback((patch: SelectionPatch) => {
    setSelection((current) => {
      const next = mergeSelection(current, patch);
      if (typeof window !== "undefined") {
        try {
          window.localStorage.setItem(STORAGE_KEY, JSON.stringify(next));
        } catch {
          // storage unavailable: keep in-memory selection only
        }
      }
      return next;
    });
  }, []);

  return { selection, hydrated, updateSelection };
}

export interface WorkbenchTabProps {
  selection: WorkbenchSelection;
  onSelect: (patch: SelectionPatch) => void;
  onNavigate: (tab: TabId) => void;
}