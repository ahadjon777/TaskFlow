export const STATUS_LABELS = {
  new: "Yangi",
  in_progress: "Jarayonda",
  done: "Bajarilgan",
  cancelled: "Bekor qilingan",
};

export const PRIORITY_LABELS = {
  low: "Past",
  medium: "O‘rta",
  high: "Yuqori",
  urgent: "Shoshilinch",
};

export function formatDate(value) {
  if (!value) return "—";
  const [y, m, d] = value.slice(0, 10).split("-");
  return `${d}.${m}.${y}`;
}

export function formatDateTime(value) {
  if (!value) return "—";
  const date = new Date(value);
  return date.toLocaleString("uz-UZ", { dateStyle: "short", timeStyle: "short" });
}

export const ROLE_LABELS = {
  superadmin: "Super admin",
  manager: "Rahbar",
  employee: "Xodim",
};

export const SOUND_OPTIONS = [
  { value: "Default", label: "Standart xabar ovozi" },
  { value: "Reminder", label: "Eslatma ovozi" },
  { value: "IM", label: "Tezkor xabar (IM)" },
  { value: "Mail", label: "Xat (Mail)" },
  { value: "SMS", label: "SMS" },
  { value: "LoopingAlarm", label: "Signal (takrorlanadi)" },
  { value: "LoopingCall", label: "Qo‘ng‘iroq (takrorlanadi)" },
  { value: "Silent", label: "Ovozsiz" },
];
