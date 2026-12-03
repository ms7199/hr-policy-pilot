/**
 * Everything the home page says, in one place. Written for HR teams and employees,
 * not engineers: no implementation details here.
 *
 * Facts come from the Zentrova demo company (fictional): its real policy documents,
 * employee list and test questions in data/Zentrova_HR_test_dataset/.
 */

export const SNAPSHOT_NOTE = "Numbers from the Zentrova demo company (fictional).";

// ---------------------------------------------------------------- opening

export const FACTS: readonly { value: number; label: string }[] = [
  { value: 14, label: "policy documents in one place" },
  { value: 3, label: "country offices covered" },
  { value: 420, label: "employees who can ask" },
];

// ---------------------------------------------------------------- story

export interface Scene {
  id: "pdfs" | "queue" | "old" | "answer";
  kicker: string;
  title: string;
  body: string;
}

export const SCENES: readonly Scene[] = [
  {
    id: "pdfs",
    kicker: "Day 3",
    title: "Fourteen PDFs. One simple question.",
    body: "Aarav joined Zentrova's Bengaluru office on Monday. He wants to plan a December trip and needs to know how much leave carries into next year. The answer is somewhere in 14 policy documents. The leave policy alone runs to 9 pages.",
  },
  {
    id: "queue",
    kicker: "Meanwhile, in HR",
    title: "Meera has answered this before. Forty times.",
    body: "Every new joiner asks Meera the same handful of questions. Each one means finding the right policy, the right version and the right country section, again.",
  },
  {
    id: "old",
    kicker: "The trap",
    title: "The old answer is still out there.",
    body: "A forwarded email still carries Leave Policy v2.1, which said 30 days. It was replaced on 1 January 2026. Anyone who trusts it plans the wrong trip.",
  },
  {
    id: "answer",
    kicker: "With PolicyPilot",
    title: "45 days. §5.1, pages 3–4.",
    body: "Aarav asks in plain words. The answer comes from the current policy, for India, with the exact section to check. Meera's queue gets shorter.",
  },
];

// ---------------------------------------------------------------- how it works

export const STEPS: readonly { title: string; body: string }[] = [
  {
    title: "HR uploads the policies once",
    body: "PDFs, Word files, even scanned pages. When a policy changes, HR uploads the new version and the old one is retired straight away.",
  },
  {
    title: "Employees ask in plain words",
    body: "“Can I carry leave into next year?” No need to know which document, section or version to look in.",
  },
  {
    title: "They get the answer and its source",
    body: "A short answer for their own country, with the policy, version, section and page to check it against.",
  },
];

// ---------------------------------------------------------------- specimen (real §5.1 text)

export const SPECIMEN = {
  docCode: "ZT-HR-002",
  docTitle: "Global Leave and Time Off Policy",
  version: "v3.0",
  effective: "effective 1 Jan 2026",
  pages: "pp. 3–4",
  part: "5. India",
  applies:
    "This section applies to employees of Zentrova Technologies Private Limited based in Bengaluru and Ahmedabad.",
  section: "5.1 Earned leave (EL)",
  bullets: [
    {
      cite: null,
      text: "Entitlement: 18 working days in a leave year, credited at 1.5 days at the end of each completed month.",
    },
    {
      cite: 1,
      text: "Carry forward: unused earned leave is carried forward to the next leave year up to a maximum balance of 45 days. Any balance above 45 days on 31 December lapses.",
    },
    {
      cite: 2,
      text: "Encashment: earned leave is encashed only at separation, up to 45 days, at the rate of the last drawn monthly basic salary divided by 26 for each day. There is no encashment during service.",
    },
  ],
  question: "How much earned leave can I carry forward to next year?",
  answer: [
    {
      cite: 1,
      text: "You can carry unused earned leave into the next year up to a maximum balance of 45 days. Anything above 45 days on 31 December lapses.",
    },
    {
      cite: 2,
      text: "Leave isn't paid out while you're employed; up to 45 days are encashed when you leave the company.",
    },
  ],
  footnote: "ZT-HR-002 · v3.0 · §5.1 · pp. 3–4",
} as const;

// ---------------------------------------------------------------- countries (test question Q18 + Q69)

export interface CountryAnswer {
  id: "in" | "gb" | "ae" | "sg";
  label: string;
  office: string;
  answer: string | null;
  note: string;
}

export const COUNTRY_QUESTION = "Can my probation be extended?";

export const COUNTRY_SOURCE = "ZT-HR-001 Employee Handbook · v5.2 · §2.4";

export const COUNTRY_ANSWERS: readonly CountryAnswer[] = [
  {
    id: "in",
    label: "India",
    office: "Bengaluru · Ahmedabad",
    answer: "Probation is 6 months. It can be extended once, by up to 3 months.",
    note: "Same rule as the UK.",
  },
  {
    id: "gb",
    label: "United Kingdom",
    office: "UK office",
    answer: "Probation is 6 months. It can be extended once, by up to 3 months.",
    note: "Same rule as India.",
  },
  {
    id: "ae",
    label: "UAE",
    office: "Dubai",
    answer: "Probation is 6 months, and in the UAE it cannot be extended.",
    note: "Different from India and the UK. Answering with their rule would be wrong here.",
  },
  {
    id: "sg",
    label: "Singapore",
    office: "No office",
    answer: null,
    note: "Zentrova's policies don't cover a Singapore office, so there is nothing to quote. Ask HR.",
  },
];

// ---------------------------------------------------------------- who it helps

export const AUDIENCES: readonly { who: string; gets: readonly string[] }[] = [
  {
    who: "Employees",
    gets: [
      "Answers in seconds, any time, without waiting on HR.",
      "Rules for their own country, not someone else's.",
      "A source to check, so they can trust the answer.",
    ],
  },
  {
    who: "HR teams",
    gets: [
      "Fewer repeat questions in the inbox.",
      "One place to publish and update every policy.",
      "Old versions stop circulating the moment a new one is uploaded.",
    ],
  },
  {
    who: "The company",
    gets: [
      "Everyone gets the same, current answer.",
      "New joiners settle in faster.",
      "Each company's policies and people are kept entirely separate.",
    ],
  },
];

// ---------------------------------------------------------------- promises

export const GUARANTEES: readonly { promise: string; how: string }[] = [
  {
    promise: "It won't guess.",
    how: "Every answer comes from your policies and shows where it came from. If the policies don't cover a question, it says so and points to HR.",
  },
  {
    promise: "It won't quote last year's policy.",
    how: "When HR uploads a new version, the old one stops being used immediately. Only current policies are ever quoted.",
  },
  {
    promise: "It won't mix up companies.",
    how: "Each company's policies and people are kept entirely separate. Nobody can see another company's documents.",
  },
  {
    promise: "It won't use your personal records to answer.",
    how: "Answers are written from policy text only. Employee details are never shared to write them.",
  },
];

// ---------------------------------------------------------------- HR register (real documents)

export interface RegisterRow {
  code: string;
  title: string;
  version: string;
  format: "PDF" | "Word" | "Scanned PDF";
  status: "active" | "superseded";
}

export const REGISTER: readonly RegisterRow[] = [
  {
    code: "ZT-HR-001",
    title: "Employee Handbook",
    version: "5.2",
    format: "PDF",
    status: "active",
  },
  { code: "ZT-HR-002", title: "Leave Policy", version: "3.0", format: "PDF", status: "active" },
  { code: "ZT-HR-002", title: "Leave Policy", version: "2.1", format: "PDF", status: "superseded" },
  { code: "ZT-HR-003", title: "Code of Conduct", version: "4.0", format: "Word", status: "active" },
  {
    code: "ZT-HR-004",
    title: "POSH and Dignity at Work",
    version: "3.1",
    format: "PDF",
    status: "active",
  },
  {
    code: "ZT-HR-005",
    title: "Attendance and Working Hours",
    version: "2.3",
    format: "Word",
    status: "active",
  },
  {
    code: "ZT-HR-006",
    title: "Hybrid and Remote Work",
    version: "2.0",
    format: "Word",
    status: "active",
  },
  {
    code: "ZT-HR-007",
    title: "Travel and Expense Policy",
    version: "4.1",
    format: "PDF",
    status: "active",
  },
  {
    code: "ZT-HR-008",
    title: "Compensation, Payroll and Benefits",
    version: "3.2",
    format: "PDF",
    status: "active",
  },
  {
    code: "ZT-HR-009",
    title: "Performance Management",
    version: "2.4",
    format: "Word",
    status: "active",
  },
  {
    code: "ZT-HR-010",
    title: "IT and Information Security",
    version: "5.0",
    format: "Word",
    status: "active",
  },
  {
    code: "ZT-HR-011",
    title: "Separation and Exit Policy",
    version: "3.0",
    format: "Word",
    status: "active",
  },
  {
    code: "ZT-HR-012",
    title: "Holiday Calendar 2027",
    version: "1.0",
    format: "PDF",
    status: "active",
  },
  {
    code: "ZT-HR-013",
    title: "Medical Insurance Benefits Guide 2026–27",
    version: "1.0",
    format: "Scanned PDF",
    status: "active",
  },
];

// ---------------------------------------------------------------- product demo (opening)

export const DEMO = {
  company: "Zentrova Technologies",
  asker: "Aarav · Bengaluru, India",
  question: "Can I carry my earned leave into next year?",
  placeholder: "Ask about leave, travel, pay, working hours…",
  checking: "Checking Zentrova's 14 policies",
  answer: "Yes, up to a maximum balance of 45 days. Anything above 45 days on 31 December lapses.",
  source: "ZT-HR-002 · Leave Policy · v3.0 · §5.1 · pp. 3–4",
  sourceHeading: "5.1 Earned leave (EL)",
  sourceBefore:
    "Entitlement: 18 working days in a leave year, credited at 1.5 days at the end of each completed month.",
  sourceCited:
    "Carry forward: unused earned leave is carried forward to the next leave year up to a maximum balance of 45 days. Any balance above 45 days on 31 December lapses.",
  sourceAfter: "Encashment: earned leave is encashed only at separation, up to 45 days…",
} as const;

// ---------------------------------------------------------------- try it (sample questions from the test set)

export interface SampleQuestion {
  id: string;
  question: string;
  country: "India" | "United Kingdom" | "UAE" | "All offices" | "Singapore";
  answer: string | null;
  source: string | null;
  note?: string;
}

/** Answers follow the expected answers in Zentrova's test question set (question IDs in comments). */
export const SAMPLE_QUESTIONS: readonly SampleQuestion[] = [
  {
    id: "maternity-in", // Q05
    question: "How long is maternity leave for a first child?",
    country: "India",
    answer:
      "26 weeks at full pay. Up to 8 weeks of it can be taken before the expected date of delivery. You need to have worked at least 80 days in the previous 12 months.",
    source: "ZT-HR-002 · Leave Policy · v3.0 · §5.4, Table 3",
  },
  {
    id: "sick-ae", // Q08
    question: "How much sick leave is paid?",
    country: "UAE",
    answer:
      "After probation, up to 90 days a year: the first 15 days at full pay, the next 30 days at half pay, and the next 45 days unpaid.",
    source: "ZT-HR-002 · Leave Policy · v3.0 · §7.2, Table 5",
  },
  {
    id: "annual-gb", // Q10
    question: "How much annual leave do I get?",
    country: "United Kingdom",
    answer:
      "25 working days plus 8 bank holidays. After your third year you get 1 extra day for each completed year of service, up to 28 days.",
    source: "ZT-HR-002 · Leave Policy · v3.0 · §6.1",
    note: "The retired version 2.1 said 24 days. Only the version in force is used.",
  },
  {
    id: "office-days", // Q34
    question: "Which days do I have to be in the office?",
    country: "All offices",
    answer:
      "At least 3 days a week. Tuesday and Thursday are anchor days for everyone, and your team chooses the third day.",
    source: "ZT-HR-006 · Hybrid and Remote Work · v2.0 · §3",
  },
  {
    id: "business-class", // Q39
    question: "I'm L6. Can I fly business class to London?",
    country: "All offices",
    answer:
      "No. L6 and L7 travel premium economy on flights longer than 6 hours. Business class is only for L8.",
    source: "ZT-HR-007 · Travel and Expense Policy · v4.1 · Table 2",
  },
  {
    id: "expense-deadline", // Q41
    question: "By when do I have to submit my expense claim?",
    country: "All offices",
    answer:
      "Within 30 days of the end of the trip. After 30 days it needs your department head's approval, and after 60 days it isn't paid without written approval from the Chief Financial Officer.",
    source: "ZT-HR-007 · Travel and Expense Policy · v4.1 · §9, Table 6",
  },
  {
    id: "notice-in", // Q52
    question: "What is my notice period at level L4?",
    country: "India",
    answer: "90 days once you are confirmed, or 15 days while you are still on probation.",
    source: "ZT-HR-011 · Separation and Exit Policy · v3.0 · Table 1",
  },
  {
    id: "notice-sg", // Q69
    question: "What is the notice period in the Singapore office?",
    country: "Singapore",
    answer: null,
    source: null,
    note: "Zentrova's policies don't mention a Singapore office, so there is no rule to quote. It won't borrow another country's answer. Ask HR.",
  },
];
