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
}
export type webhooks = Record<string, never>;
export interface components {
    schemas: {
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
        HealthChecks: {
            cache: components["schemas"]["CheckResult"];
            database: components["schemas"]["CheckResult"];
            worker: components["schemas"]["CheckResult"];
        };
        Liveness: {
            status: components["schemas"]["LivenessStatusEnum"];
        };
        /**
         * @description * `ok` - ok
         * @enum {string}
         */
        LivenessStatusEnum: "ok";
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
}
