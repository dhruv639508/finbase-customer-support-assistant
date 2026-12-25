export const CATEGORY_LABELS = {
  fixed_deposits_wealth: "Fixed Deposits & Wealth",
  payments_upi: "Payments & UPI",
  credit_cards: "Credit Cards",
  savings_banking: "Savings & Banking",
  personal_loans: "Personal Loans",
  kyc_security: "KYC & Security",
};

export const SUGGESTED_QUESTIONS = [
  {
    id: "fd",
    category: "Fixed Deposits",
    question:
      "What is the FD interest rate for senior citizens on a 1 year to less than 2 years tenure?",
    accent: "emerald",
  },
  {
    id: "upi",
    category: "Payments & UPI",
    question:
      "What is the UPI transfer limit during the first 24-hour cooling period after resetting my PIN?",
    accent: "blue",
  },
  {
    id: "cc",
    category: "Credit Cards",
    question:
      "What is the annual fee, waiver threshold, and lounge access on the FinBase Luxe Credit Card?",
    accent: "indigo",
  },
  {
    id: "savings",
    category: "Savings & Banking",
    question:
      "What are the tiered interest rate slabs and free ATM withdrawal limits for a FinBase Savings Account?",
    accent: "teal",
  },
  {
    id: "loans",
    category: "Personal Loans",
    question:
      "What is the minimum CIBIL score, salary, and processing fee for a salaried personal loan?",
    accent: "violet",
  },
  {
    id: "kyc",
    category: "KYC & Security",
    question:
      "What are the Video KYC operating hours and what is the zero liability timeline for fraud reporting?",
    accent: "amber",
  },
];

export function formatCategoryLabel(category) {
  if (!category) return "Knowledge Base";
  return (
    CATEGORY_LABELS[category] ||
    category
      .split("_")
      .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
      .join(" ")
  );
}

export function formatTime(dateInput) {
  const date = dateInput instanceof Date ? dateInput : new Date(dateInput);
  return date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}
