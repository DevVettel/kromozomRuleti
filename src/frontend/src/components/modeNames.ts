import type { ModeCode, ModeStatus } from "../api/types";

/** CLAUDE.md §4'teki sabit sözlüğün kullanıcıya görünen Türkçe adları. */
export const MODE_NAMES: Record<ModeCode, string> = {
  AD: "Otozomal dominant",
  AR: "Otozomal resesif",
  XLD: "X'e bağlı dominant",
  XLR: "X'e bağlı resesif",
  YL: "Y'ye bağlı",
  MT: "Mitokondriyal",
};

export const STATUS_TEXT: Record<ModeStatus, string> = {
  consistent: "Mümkün",
  inconsistent: "İmkânsız",
  too_complex: "Hesaplanamadı",
};
