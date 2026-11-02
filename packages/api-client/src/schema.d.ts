/**
 * GENERATED from packages/api-client/schema.yml by scripts/generate.mjs — do not edit.
 * Regenerate with `just gen-client`.
 */

export interface paths {
    "/api/v1/health/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Readiness — checks database, cache and worker
         * @description Readiness: database, cache and worker. 200 only when everything is ok, otherwise 503.
         */
        get: operations["health_readiness"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/health/live/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Liveness — process is up (no dependency checks)
         * @description Liveness: the process is up. No dependency checks (used by Docker healthchecks).
         */
        get: operations["health_liveness"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/me/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["me_retrieve"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch: operations["me_partial_update"];
        trace?: never;
    };
    "/api/v1/me/avatar/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put: operations["me_avatar_update"];
        post?: never;
        delete: operations["me_avatar_destroy"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/me/consents/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["me_consents_list"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/me/deletion/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** @description Requires a recent re-authentication (allauth reauthenticate, ≤ 5 min). */
        post: operations["me_deletion_create"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/me/export/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post: operations["me_export_create"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/me/export/{id}/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["me_export_retrieve"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/me/export/{id}/download/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["me_export_download"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
}
export type webhooks = Record<string, never>;
export interface components {
    schemas: {
        AvatarUploadRequest: {
            /** Format: binary */
            file: string;
        };
        CheckResult: {
            /** @description Error detail; present only in DEBUG or for staff requests. */
            detail?: string;
            latency_ms: number;
            status: components["schemas"]["CheckStatusEnum"];
        };
        /**
         * @description * `ok` - ok
         *     * `fail` - fail
         * @enum {string}
         */
        CheckStatusEnum: "ok" | "fail";
        ConsentRecord: {
            /** Format: date-time */
            readonly granted_at: string;
            readonly privacy_version: string;
            readonly purpose: components["schemas"]["PurposeEnum"];
            readonly source: components["schemas"]["SourceEnum"];
            readonly terms_version: string;
        };
        DataExport: {
            /** Format: date-time */
            readonly created_at: string;
            readonly download_url: string | null;
            /** Format: date-time */
            readonly expires_at: string | null;
            /** Format: uuid */
            readonly id: string;
            readonly status: components["schemas"]["DataExportStatusEnum"];
        };
        /**
         * @description * `pending` - Pending
         *     * `ready` - Ready
         *     * `failed` - Failed
         * @enum {string}
         */
        DataExportStatusEnum: "pending" | "ready" | "failed";
        DeletionScheduled: {
            /** Format: date-time */
            deletion_scheduled_for: string;
        };
        HealthChecks: {
            cache: components["schemas"]["CheckResult"];
            database: components["schemas"]["CheckResult"];
            worker: components["schemas"]["CheckResult"];
        };
        /**
         * @description * `en` - English
         *     * `hi` - हिन्दी
         * @enum {string}
         */
        LanguageEnum: "en" | "hi";
        Liveness: {
            status: components["schemas"]["LivenessStatusEnum"];
        };
        /**
         * @description * `ok` - ok
         * @enum {string}
         */
        LivenessStatusEnum: "ok";
        Me: {
            readonly avatar_url: string | null;
            /** Format: date-time */
            readonly date_joined: string;
            /**
             * Email address
             * Format: email
             */
            readonly email: string;
            readonly email_verified: boolean;
            readonly full_name: string;
            readonly has_usable_password: boolean;
            readonly id: number;
            readonly is_staff: boolean;
            readonly mfa_enabled: boolean;
            readonly phone: string;
            readonly preferred_language: components["schemas"]["LanguageEnum"];
            readonly roles: string[];
        };
        PatchedMeUpdateRequest: {
            full_name?: string;
            phone?: string;
            preferred_language?: components["schemas"]["LanguageEnum"];
        };
        /**
         * @description * `account` - Account (terms & privacy)
         * @enum {string}
         */
        PurposeEnum: "account";
        ServiceStatus: {
            checks: components["schemas"]["HealthChecks"];
            status: components["schemas"]["ServiceStatusEnum"];
            /** Format: date-time */
            time: string;
            version: string;
        };
        /**
         * @description * `ok` - ok
         *     * `degraded` - degraded
         *     * `down` - down
         * @enum {string}
         */
        ServiceStatusEnum: "ok" | "degraded" | "down";
        /**
         * @description * `email_signup` - Email sign-up
         *     * `google` - Google
         *     * `facebook` - Facebook
         *     * `dummy` - Dummy (tests)
         * @enum {string}
         */
        SourceEnum: "email_signup" | "google" | "facebook" | "dummy";
    };
    responses: never;
    parameters: never;
    requestBodies: never;
    headers: never;
    pathItems: never;
}
export type $defs = Record<string, never>;
export interface operations {
    health_readiness: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ServiceStatus"];
                };
            };
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ServiceStatus"];
                };
            };
        };
    };
    health_liveness: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Liveness"];
                };
            };
        };
    };
    me_retrieve: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Me"];
                };
            };
        };
    };
    me_partial_update: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: {
            content: {
                "application/json": components["schemas"]["PatchedMeUpdateRequest"];
                "application/x-www-form-urlencoded": components["schemas"]["PatchedMeUpdateRequest"];
                "multipart/form-data": components["schemas"]["PatchedMeUpdateRequest"];
            };
        };
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Me"];
                };
            };
        };
    };
    me_avatar_update: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "multipart/form-data": components["schemas"]["AvatarUploadRequest"];
            };
        };
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Me"];
                };
            };
        };
    };
    me_avatar_destroy: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description No response body */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    me_consents_list: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ConsentRecord"][];
                };
            };
        };
    };
    me_deletion_create: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            202: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DeletionScheduled"];
                };
            };
            /** @description Re-authentication required */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Staff with roles cannot self-delete */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    me_export_create: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            202: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataExport"];
                };
            };
            /** @description Max 3 per day */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    me_export_retrieve: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DataExport"];
                };
            };
        };
    };
    me_export_download: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description JSON file attachment */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
}
