/**
 * The institute service of Shreeji Tutorials, formerly Vidya Setu (slice 024): typed calls to /api/v1/setu/ (browser only, own pages only).
 * What a person may do comes from the API (`roles`, `gate`, `status`); nothing is decided here.
 */
import { createApiClient, type Schemas } from "@moc/api-client";
import { getConfig, readCookie } from "./auth";

export type Setu = Schemas["Setu"];
export type Place = Schemas["Place"];
export type Application = Schemas["Application"];
export type Institute = Schemas["Institute"];
export type Person = Schemas["Person"];
export type Invite = Schemas["Invite"];
export type NewInvite = Schemas["NewInvite"];
export type Invitation = Schemas["Invitation"];
export type InstituteRecord = Schemas["Record"];
export type Role = Schemas["InstituteRoleEnum"];

export type Course = Schemas["Course"];
export type Batch = Schemas["Batch"];
export type BatchValues = Schemas["BatchWriteRequest"];
export type FormPart = Schemas["FormPart"];
export type FormItem = Schemas["FormItem"];
export type Question = Schemas["Question"];
export type InstituteForm = Schemas["Form"];
export type RegistrationRow = Schemas["RegistrationRow"];
export type Registration = Schemas["Registration"];
export type RegistrationStatus = Schemas["RegistrationStatusEnum"];
export type Seat = Schemas["SeatRequest"];
export type StudentRow = Schemas["StudentRow"];
export type Student = Schemas["Student"];
export type StudentLine = Schemas["StudentLog"];
export type StudentPaper = Schemas["StudentPaper"];
export type Slip = Schemas["Slip"];
export type Language = "en" | "hi";
export type InstitutePage = Schemas["Page"];
export type PageContent = Schemas["PageContent"];
export type PublicPage = Schemas["PublicPage"];
export type OpenInstitute = Schemas["OpenInstitute"];
export type MyRegistration = Schemas["MyRegistration"];
export type MyStudent = Schemas["MyStudent"];
/** Form field → what was typed. */
export type Answers = Record<string, unknown>;

export const ROLES: readonly Role[] = ["head", "front_desk", "page_manager", "teacher"];
export const KINDS = ["coaching", "school", "college"] as const;

let client: ReturnType<typeof createApiClient> | null = null;
function api() {
  client ??= createApiClient({ csrfToken: () => readCookie("csrftoken") });
  return client;
}

/** `code`: why a rule said no ("last_head", "paused"…); `fields`: what is wrong with a form. */
export type Result<T> = { data?: T; status: number; code?: string; fields?: Record<string, string[]> };

type Answer<T> = { data?: T; error?: unknown; response: Response };

function result<T>({ data, error, response }: Answer<T>): Result<T> {
  const body = (error ?? {}) as Record<string, unknown>;
  const code = typeof body.code === "string" ? body.code : undefined;
  const fields = response.status === 400 && !code ? (body as Record<string, string[]>) : undefined;
  return { data: response.ok ? data : undefined, status: response.status, code, fields };
}

/** A failed connection is an answer too: status 0. */
async function ask<T>(call: () => Promise<Answer<T>>, write = false): Promise<Result<T>> {
  try {
    if (write) await getConfig(); // ensures the CSRF cookie
    return result(await call());
  } catch {
    return { status: 0 };
  }
}

export const getSetu = () => ask<Setu>(() => api().GET("/api/v1/setu/"));

// ── Applying ────────────────────────────────────────────────────────────────────────────────

export const getApplication = (slug: string) =>
  ask<Application>(() => api().GET("/api/v1/setu/applications/{slug}/", { params: { path: { slug } } }));

/** Plain fetch: for a form with a file (the browser sets the multipart boundary itself) and an answer that is a file. */
const plain = <T>(rest: string, method: "POST" | "PUT", body?: FormData, read: "json" | "blob" = "json") =>
  ask<T>(async () => {
    const response = await fetch(`/api/v1/setu/${rest}`, {
      method,
      body,
      credentials: "include",
      headers: { "X-CSRFToken": readCookie("csrftoken") ?? "" },
    });
    if (response.ok) return { data: (await response[read]()) as T, response };
    return { error: (await response.json().catch(() => undefined)) as unknown, response };
  }, true);

/** With `slug`: the same application, corrected. */
export const sendApplication = (form: FormData, slug?: string) =>
  plain<{ slug: string }>(`applications/${slug ? `${slug}/` : ""}`, slug ? "PUT" : "POST", form);

// ── The head's code ─────────────────────────────────────────────────────────────────────────

export const sendCode = () => ask(() => api().POST("/api/v1/setu/code/"), true);
export const checkCode = (code: string) => ask(() => api().POST("/api/v1/setu/code/check/", { body: { code } }), true);

// ── Inside an institute ─────────────────────────────────────────────────────────────────────

export const getInstitute = (slug: string) =>
  ask<Institute>(() => api().GET("/api/v1/setu/institutes/{slug}/", { params: { path: { slug } } }));

export const changeDetails = (slug: string, body: Schemas["PatchedDetailsRequest"]) =>
  ask<Institute>(() => api().PATCH("/api/v1/setu/institutes/{slug}/", { params: { path: { slug } }, body }), true);

export const getPeople = (slug: string) =>
  ask<Person[]>(() => api().GET("/api/v1/setu/institutes/{slug}/people/", { params: { path: { slug } } }));

export const changeRoles = (slug: string, id: number, roles: Role[]) =>
  ask<Person>(
    () =>
      api().PATCH("/api/v1/setu/institutes/{slug}/people/{id}/", { params: { path: { slug, id } }, body: { roles } }),
    true,
  );

export const removePerson = (slug: string, id: number) =>
  ask(() => api().DELETE("/api/v1/setu/institutes/{slug}/people/{id}/", { params: { path: { slug, id } } }), true);

export const getInvites = (slug: string) =>
  ask<Invite[]>(() => api().GET("/api/v1/setu/institutes/{slug}/invites/", { params: { path: { slug } } }));

export const makeInvite = (slug: string, name: string, roles: Role[]) =>
  ask<NewInvite>(
    () => api().POST("/api/v1/setu/institutes/{slug}/invites/", { params: { path: { slug } }, body: { name, roles } }),
    true,
  );

export const withdrawInvite = (slug: string, id: number) =>
  ask(() => api().DELETE("/api/v1/setu/institutes/{slug}/invites/{id}/", { params: { path: { slug, id } } }), true);

export const getRecords = (slug: string) =>
  ask<InstituteRecord[]>(() => api().GET("/api/v1/setu/institutes/{slug}/records/", { params: { path: { slug } } }));

// ── The person with an invitation ───────────────────────────────────────────────────────────

export const getInvitation = (token: string) =>
  ask<Invitation>(() => api().GET("/api/v1/setu/invites/{token}/", { params: { path: { token } } }));

export const acceptInvitation = (token: string) =>
  ask<{ slug: string }>(() => api().POST("/api/v1/setu/invites/{token}/", { params: { path: { token } } }), true);

// ── Courses, batches and the form (slice 025) ───────────────────────────────────────────────

export const getCourses = (slug: string) =>
  ask<Course[]>(() => api().GET("/api/v1/setu/institutes/{slug}/courses/", { params: { path: { slug } } }));

/** With `id`: the same course, changed. */
export const saveCourse = (slug: string, body: Schemas["CourseRequest"], id?: number) =>
  ask<Course>(
    () =>
      id
        ? api().PATCH("/api/v1/setu/institutes/{slug}/courses/{id}/", { params: { path: { slug, id } }, body })
        : api().POST("/api/v1/setu/institutes/{slug}/courses/", { params: { path: { slug } }, body }),
    true,
  );

export const deleteCourse = (slug: string, id: number) =>
  ask(() => api().DELETE("/api/v1/setu/institutes/{slug}/courses/{id}/", { params: { path: { slug, id } } }), true);

export const getBatches = (slug: string) =>
  ask<Batch[]>(() => api().GET("/api/v1/setu/institutes/{slug}/batches/", { params: { path: { slug } } }));

export const addBatch = (slug: string, body: BatchValues) =>
  ask<Batch>(() => api().POST("/api/v1/setu/institutes/{slug}/batches/", { params: { path: { slug } }, body }), true);

export const changeBatch = (slug: string, id: number, body: Partial<BatchValues>) =>
  ask<Batch>(
    () => api().PATCH("/api/v1/setu/institutes/{slug}/batches/{id}/", { params: { path: { slug, id } }, body }),
    true,
  );

export const deleteBatch = (slug: string, id: number) =>
  ask(() => api().DELETE("/api/v1/setu/institutes/{slug}/batches/{id}/", { params: { path: { slug, id } } }), true);

export const getBatchStudents = (slug: string, id: number) =>
  ask<Schemas["Classmate"][]>(() =>
    api().GET("/api/v1/setu/institutes/{slug}/batches/{id}/students/", { params: { path: { slug, id } } }),
  );

export const getForm = (slug: string) =>
  ask<InstituteForm>(() => api().GET("/api/v1/setu/institutes/{slug}/form/", { params: { path: { slug } } }));

export const changeForm = (slug: string, body: Schemas["FormWriteRequest"]) =>
  ask<InstituteForm>(
    () => api().PUT("/api/v1/setu/institutes/{slug}/form/", { params: { path: { slug } }, body }),
    true,
  );

// ── Registrations and students (slice 025) ──────────────────────────────────────────────────

/** Without `status`: everything undecided. */
export const getRegistrations = (slug: string, status?: RegistrationStatus) =>
  ask<Schemas["Registrations"]>(() =>
    api().GET("/api/v1/setu/institutes/{slug}/registrations/", { params: { path: { slug }, query: { status } } }),
  );

export const getRegistration = (slug: string, id: number) =>
  ask<Registration>(() =>
    api().GET("/api/v1/setu/institutes/{slug}/registrations/{id}/", { params: { path: { slug, id } } }),
  );

export const markContact = (slug: string, id: number) =>
  ask<Registration>(
    () => api().POST("/api/v1/setu/institutes/{slug}/registrations/{id}/contact/", { params: { path: { slug, id } } }),
    true,
  );

export const markWaiting = (slug: string, id: number) =>
  ask<Registration>(
    () => api().POST("/api/v1/setu/institutes/{slug}/registrations/{id}/waiting/", { params: { path: { slug, id } } }),
    true,
  );

export const declineRegistration = (slug: string, id: number, reason: string) =>
  ask<Registration>(
    () =>
      api().POST("/api/v1/setu/institutes/{slug}/registrations/{id}/decline/", {
        params: { path: { slug, id } },
        body: { reason },
      }),
    true,
  );

export const acceptRegistration = (slug: string, id: number, body: Seat) =>
  ask<Student>(
    () =>
      api().POST("/api/v1/setu/institutes/{slug}/registrations/{id}/accept/", { params: { path: { slug, id } }, body }),
    true,
  );

export type StudentSearch = { q?: string; course?: number; status?: Schemas["StudentStatusEnum"]; page?: number };

export const getStudents = (slug: string, query: StudentSearch) =>
  ask<Schemas["Students"]>(() =>
    api().GET("/api/v1/setu/institutes/{slug}/students/", { params: { path: { slug }, query } }),
  );

export const addStudent = (slug: string, body: Schemas["AddRequest"]) =>
  ask<Student>(
    () => api().POST("/api/v1/setu/institutes/{slug}/students/", { params: { path: { slug } }, body }),
    true,
  );

export const getStudent = (slug: string, id: number) =>
  ask<Student>(() => api().GET("/api/v1/setu/institutes/{slug}/students/{id}/", { params: { path: { slug, id } } }));

export const changeStudent = (slug: string, id: number, body: Partial<Schemas["PatchedStudentWriteRequest"]>) =>
  ask<Student>(
    () =>
      api().PATCH("/api/v1/setu/institutes/{slug}/students/{id}/", {
        params: { path: { slug, id } },
        body: { agreed: false, ...body },
      }),
    true,
  );

export const deleteStudent = (slug: string, id: number, reason: string) =>
  ask(
    () =>
      api().DELETE("/api/v1/setu/institutes/{slug}/students/{id}/", {
        params: { path: { slug, id }, query: { reason } },
      }),
    true,
  );

export const disconnectAccount = (slug: string, id: number, access: number) =>
  ask(
    () =>
      api().DELETE("/api/v1/setu/institutes/{slug}/students/{id}/access/{access}/", {
        params: { path: { slug, id, access } },
      }),
    true,
  );

export const getStudentLog = (slug: string, id: number) =>
  ask<StudentLine[]>(() =>
    api().GET("/api/v1/setu/institutes/{slug}/students/{id}/log/", { params: { path: { slug, id } } }),
  );

// ── Papers, slips and files (slice 025) ─────────────────────────────────────────────────────

const inside = (slug: string, rest: string) => `/api/v1/setu/institutes/${slug}/${rest}`;

export const emptyFormAddress = (slug: string, language: Language) => inside(slug, `form.pdf?language=${language}`);
export const studentFormAddress = (slug: string, id: number, language: Language) =>
  inside(slug, `students/${id}/form.pdf?language=${language}`);
export const studentsFileAddress = (slug: string, language: Language) =>
  inside(slug, `students.csv?language=${language}`);
export const paperAddress = (slug: string, id: number, paper: number) =>
  inside(slug, `students/${id}/papers/${paper}/`);
export const classmatePhotoAddress = (slug: string, batch: number, photo: number) =>
  inside(slug, `batches/${batch}/photos/${photo}/`);

/** The only time the code is shown: the PDF has to be kept or printed. */
export const makeSlip = (slug: string, id: number, language: Language) =>
  plain<Blob>(`institutes/${slug}/students/${id}/slip/?language=${language}`, "POST", undefined, "blob");

export async function addPaper(slug: string, id: number, form: FormData): Promise<Result<StudentPaper>> {
  const answer = await plain<StudentPaper>(`institutes/${slug}/students/${id}/papers/`, "POST", form);
  const why = answer.fields?.file?.[0];
  return why ? { ...answer, code: why === "too_large" ? "paper_too_large" : why } : answer;
}

export const deletePaper = (slug: string, id: number, paper: number) =>
  ask(
    () =>
      api().DELETE("/api/v1/setu/institutes/{slug}/students/{id}/papers/{paper}/", {
        params: { path: { slug, id, paper } },
      }),
    true,
  );

export const getSlip = (code: string) =>
  ask<Slip>(() => api().GET("/api/v1/setu/join/{code}/", { params: { path: { code } } }));

export const joinStudent = (code: string, relation: Schemas["JoinRequest"]["relation"]) =>
  ask(() => api().POST("/api/v1/setu/join/{code}/", { params: { path: { code } }, body: { relation } }), true);

// ── The public page (slice 025) ─────────────────────────────────────────────────────────────

export const getPage = (slug: string) =>
  ask<InstitutePage>(() => api().GET("/api/v1/setu/institutes/{slug}/page/", { params: { path: { slug } } }));

export const savePage = (slug: string, body: PageContent) =>
  ask<InstitutePage>(
    () => api().PUT("/api/v1/setu/institutes/{slug}/page/", { params: { path: { slug } }, body }),
    true,
  );

export const sendPage = (slug: string) =>
  ask<InstitutePage>(
    () => api().POST("/api/v1/setu/institutes/{slug}/page/send/", { params: { path: { slug } } }),
    true,
  );

export async function addPageFile(slug: string, kind: "logo" | "picture", file: File) {
  const form = new FormData();
  form.set("kind", kind);
  form.set("file", file);
  const answer = await plain<Schemas["PageFile"]>(`institutes/${slug}/page/pictures/`, "POST", form);
  const why = answer.fields?.file?.[0];
  return why ? { ...answer, code: why } : answer;
}

export const pagePictureAddress = (slug: string, id: number) => inside(slug, `page/pictures/${id}/`);
/** For everybody, once the page is public. */
export const openPictureAddress = (slug: string, id: number) => `/api/v1/setu/open/${slug}/pictures/${id}/`;

// ── Who registers, and who sees a student (slice 025) ───────────────────────────────────────

/** What anybody reads before they register. */
export const getOpenInstitute = (slug: string) =>
  ask<OpenInstitute>(() => api().GET("/api/v1/setu/open/{slug}/", { params: { path: { slug } } }));

export const sendRegistration = (slug: string, body: Schemas["SendRequest"]) =>
  ask<{ id: number }>(
    () => api().POST("/api/v1/setu/open/{slug}/registrations/", { params: { path: { slug } }, body }),
    true,
  );

export const getMyRegistrations = () => ask<MyRegistration[]>(() => api().GET("/api/v1/setu/my/registrations/"));

export const getMyRegistration = (id: number) =>
  ask<Schemas["MyRegistrationForm"]>(() =>
    api().GET("/api/v1/setu/my/registrations/{id}/", { params: { path: { id } } }),
  );

export const correctRegistration = (id: number, body: Schemas["SendRequest"]) =>
  ask<{ id: number }>(() => api().PUT("/api/v1/setu/my/registrations/{id}/", { params: { path: { id } }, body }), true);

export const takeBackRegistration = (id: number) =>
  ask(() => api().DELETE("/api/v1/setu/my/registrations/{id}/", { params: { path: { id } } }), true);

export const getMyStudents = () => ask<MyStudent[]>(() => api().GET("/api/v1/setu/my/students/"));

// ── Documents (slice 026) ───────────────────────────────────────────────────────────────────

export type DocumentKind = Schemas["DocumentKindEnum"];
export type PaymentWay = Schemas["PaymentWayEnum"];
export type DocumentRow = Schemas["DocumentRow"];
export type IssuedDocument = Schemas["Document"];
export type DocumentSettings = Schemas["DocumentSettings"];
export type ReceiptValues = Schemas["ReceiptWriteRequest"];
export type DocumentSearch = { kind?: DocumentKind; q?: string; month?: string; student?: number; page?: number };

export const DOCUMENT_KINDS: readonly DocumentKind[] = ["receipt", "admission", "studies", "card"];
export const PAYMENT_WAYS: readonly PaymentWay[] = ["cash", "upi", "cheque", "bank", "other"];

export const getDocumentSettings = (slug: string) =>
  ask<DocumentSettings>(() =>
    api().GET("/api/v1/setu/institutes/{slug}/documents/settings/", { params: { path: { slug } } }),
  );

export const saveDocumentSettings = (slug: string, body: Schemas["DocumentSettingsRequest"]) =>
  ask<DocumentSettings>(
    () => api().PUT("/api/v1/setu/institutes/{slug}/documents/settings/", { params: { path: { slug } }, body }),
    true,
  );

export const getDocuments = (slug: string, query: DocumentSearch) =>
  ask<Schemas["Documents"]>(() =>
    api().GET("/api/v1/setu/institutes/{slug}/documents/", { params: { path: { slug }, query } }),
  );

export const getDocument = (slug: string, id: number) =>
  ask<IssuedDocument>(() =>
    api().GET("/api/v1/setu/institutes/{slug}/documents/{id}/", { params: { path: { slug, id } } }),
  );

export const makeReceipt = (slug: string, body: ReceiptValues) =>
  ask<Schemas["Made"]>(
    () => api().POST("/api/v1/setu/institutes/{slug}/documents/receipts/", { params: { path: { slug } }, body }),
    true,
  );

export const cancelDocument = (slug: string, id: number, reason: string) =>
  ask<IssuedDocument>(
    () =>
      api().POST("/api/v1/setu/institutes/{slug}/documents/{id}/cancel/", {
        params: { path: { slug, id } },
        body: { reason },
      }),
    true,
  );

export const documentPdfAddress = (slug: string, id: number) => inside(slug, `documents/${id}.pdf`);
export const receiptsFileAddress = (slug: string, language: Language) =>
  inside(slug, `receipts.csv?language=${language}`);

/** The PDF itself, to share it as a file (WhatsApp needs the file, not a link that asks for sign-in). */
export async function documentFile(slug: string, id: number): Promise<File | null> {
  try {
    const response = await fetch(documentPdfAddress(slug, id), { credentials: "include" });
    if (!response.ok) return null;
    const name = /filename="([^"]+)"/.exec(response.headers.get("Content-Disposition") ?? "")?.[1] ?? "document.pdf";
    return new File([await response.blob()], name, { type: "application/pdf" });
  } catch {
    return null;
  }
}

// ── The public check of a paper (slice 026, from the browser: the limit is per address) ────

export type Checked = Schemas["Check"];

export async function checkPaper(code: string): Promise<Result<Checked>> {
  try {
    const response = await fetch(`/api/v1/check/${encodeURIComponent(code)}/`, {
      credentials: "omit",
      cache: "no-store", // a paper cancelled a minute ago must say so
    });
    const data = response.ok ? ((await response.json()) as Checked) : undefined;
    return { data, status: response.status };
  } catch {
    return { status: 0 };
  }
}

/** A paper of one's own student, for the family. */
export const myDocumentAddress = (student: number, id: number) =>
  `/api/v1/setu/my/students/${student}/documents/${id}.pdf`;

// ── Attendance (slice 026) ──────────────────────────────────────────────────────────────────

export type Today = Schemas["Today"];
export type ClassDay = Schemas["Day"];
export type DayLine = Schemas["DayLine"];

export const getToday = (slug: string) =>
  ask<Today>(() => api().GET("/api/v1/setu/institutes/{slug}/today/", { params: { path: { slug } } }));

export const getDay = (slug: string, id: number, day: string) =>
  ask<ClassDay>(() =>
    api().GET("/api/v1/setu/institutes/{slug}/batches/{id}/days/{day}/", { params: { path: { slug, id, day } } }),
  );

export const saveDay = (slug: string, id: number, day: string, absent: number[]) =>
  ask<ClassDay>(
    () =>
      api().PUT("/api/v1/setu/institutes/{slug}/batches/{id}/days/{day}/", {
        params: { path: { slug, id, day } },
        body: { absent },
      }),
    true,
  );

export const attendancePdfAddress = (slug: string, id: number, month: string, language: Language) =>
  inside(slug, `batches/${id}/attendance.pdf?month=${month}&language=${language}`);
export const attendanceFileAddress = (slug: string, id: number, month: string) =>
  inside(slug, `batches/${id}/attendance.csv?month=${month}`);

// ── Letters and identity cards (slice 026 delivery C) ───────────────────────────────────────

export type PaperKind = "admission" | "studies" | "card";
export type PaperValues = { purpose: string; valid_until?: string };

export const makePaper = (slug: string, id: number, kind: PaperKind, body: PaperValues) => {
  const params = { path: { slug, id } };
  return ask<Schemas["Made"]>(() => {
    if (kind === "admission")
      return api().POST("/api/v1/setu/institutes/{slug}/students/{id}/documents/admission/", { params, body });
    if (kind === "studies")
      return api().POST("/api/v1/setu/institutes/{slug}/students/{id}/documents/studies/", { params, body });
    return api().POST("/api/v1/setu/institutes/{slug}/students/{id}/documents/card/", { params, body });
  }, true);
};

export const makeCards = (slug: string, id: number, language: Language, validUntil: string) => {
  const form = new FormData();
  form.set("language", language);
  if (validUntil) form.set("valid_until", validUntil);
  return plain<Blob>(`institutes/${slug}/batches/${id}/cards/`, "POST", form, "blob");
};
