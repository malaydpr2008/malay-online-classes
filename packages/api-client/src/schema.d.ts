/**
 * GENERATED from packages/api-client/schema.yml by scripts/generate.mjs — do not edit.
 * Regenerate with `just gen-client`.
 */

export interface paths {
    "/api/v1/auth/sites/{client_id}/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** @description The name of a site that may use the shared sign-in, for the plain screen (FR-005). */
        get: operations["auth_site_retrieve"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/blog/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["blog_home"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/blog/articles/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["blog_articles"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/blog/articles/{slug}/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["blog_article"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/blog/feed/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["blog_feed"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/check/{code}/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * @description `GET /api/v1/check/{code}/`: is a printed paper real? (slice 026, research R3)
         *
         *     Anybody may ask. Every unknown code gets the same answer, and one address may ask 30 times an
         *     hour, so codes can't be found by trying.
         */
        get: operations["check_retrieve"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/cms/pages/paths/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["cms_page_paths"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/cms/pages/resolve/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["cms_page_resolve"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/cms/preview/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** @description A draft from the admin's preview (research R6); the signed, short-lived token is the key. */
        get: operations["cms_preview"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/cms/saved-block-preview/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** @description A saved block from the admin's preview (slice 018a, contracts/api.md): token is the key. */
        get: operations["cms_saved_block_preview"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/cms/site/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["cms_site"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/comments/{comment_id}/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** @description The whole thread around a comment, for a link to it. */
        get: operations["comment_thread"];
        put?: never;
        post?: never;
        delete: operations["comment_delete"];
        options?: never;
        head?: never;
        patch: operations["comment_edit"];
        trace?: never;
    };
    "/api/v1/comments/{comment_id}/hide/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** @description Instructors of the course and moderators, under the staff 2FA policy. */
        post: operations["comment_hide"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/comments/{comment_id}/instructor-answer/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /** @description Instructors of the course and moderators, under the staff 2FA policy. */
        put: operations["comment_mark_answer"];
        post?: never;
        /** @description Instructors of the course and moderators, under the staff 2FA policy. */
        delete: operations["comment_unmark_answer"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/comments/{comment_id}/pin/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /** @description Instructors of the course and moderators, under the staff 2FA policy. */
        put: operations["comment_pin"];
        post?: never;
        /** @description Instructors of the course and moderators, under the staff 2FA policy. */
        delete: operations["comment_unpin"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/comments/{comment_id}/replies/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["comment_replies"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/comments/{comment_id}/report/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post: operations["comment_report"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/courses/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** @description `/courses` with facets, sort and paging (FR-018, FR-019); unknown values are ignored. */
        get: operations["courses_catalog"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/courses/{slug}/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["courses_detail"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/courses/{slug}/lessons/{lesson}/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["courses_lesson"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/courses/paths/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["courses_paths"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/courses/rows/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["courses_rows"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/donations/intents/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** @description “I donated”: anyone may report; nothing about them is stored (FR-015, FR-016). */
        post: operations["donation_intents_create"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/engagement/{kind}/{key}/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["engagement_summary"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/engagement/{kind}/{key}/comments/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["comments_list"];
        put?: never;
        post: operations["comments_create"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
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
    "/api/v1/learning-paths/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["learning_paths_list"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/learning-paths/{slug}/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["learning_paths_detail"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/masterclasses/{slug}/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["courses_masterclass"];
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
    "/api/v1/me/bookmarks/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["me_bookmarks_list"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/me/bookmarks/{kind}/{key}/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /** @description Save and unsave: idempotent (FR-025). */
        put: operations["me_bookmark_save"];
        post?: never;
        /** @description Save and unsave: idempotent (FR-025). */
        delete: operations["me_bookmark_remove"];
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
    "/api/v1/me/learning/continue/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["me_learning_continue"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/me/learning/courses/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["me_learning_courses"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/me/learning/paths/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["me_learning_paths"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/me/learning/paths/{path_key}/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["me_learning_path"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/me/likes/{kind}/{key}/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /** @description Idempotent: a retried or repeated press can't change the outcome (FR-001). */
        put: operations["me_like_add"];
        post?: never;
        /** @description Idempotent: a retried or repeated press can't change the outcome (FR-001). */
        delete: operations["me_like_remove"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/me/pages/{page_id}/edit-link/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * @description The admin editor's address of one page, for people who may edit it (018b, research R4).
         *
         *     The website's shell script asks this only for signed-in people who may open the admin, to show
         *     "Edit this page". Wagtail's own page permissions decide; every refusal (anonymous, no admin
         *     access, unknown page, may not edit) is the same 404, so the answer reveals nothing.
         */
        get: operations["me_page_edit_link"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/me/profile/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["me_profile_retrieve"];
        put: operations["me_profile_update"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/me/progress/courses/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** @description Summaries for the course cards on a page (research R10). */
        get: operations["me_progress_courses_list"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/me/progress/courses/{course_key}/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["me_progress_course_retrieve"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/me/progress/lessons/{lesson_key}/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put: operations["me_progress_lesson_report"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/me/progress/lessons/{lesson_key}/complete/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** @description Mark complete and its undo (FR-008): idempotent. */
        post: operations["me_progress_lesson_complete"];
        /** @description Mark complete and its undo (FR-008): idempotent. */
        delete: operations["me_progress_lesson_complete_undo"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/me/progress/merge/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * @description A Visitor's device progress, after sign-in (FR-016, FR-017). One bad entry can't fail others,
         *     so entries are validated one by one; only an unusable body is a 400.
         */
        post: operations["me_progress_merge"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/me/prompts/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * @description The member's answer to a gentle prompt (slice 019): "Later" on the phone card (final:
         *     never asked again, FR-006) or the "Add more about you" note dismissed (FR-014). Idempotent:
         *     the first time is kept.
         */
        post: operations["me_prompts_create"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/me/question-suggestions/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["me_question_suggestions_list"];
        put?: never;
        post: operations["me_question_suggestions_create"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/me/question-suggestions/{suggestion_id}/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch: operations["me_question_suggestions_update"];
        trace?: never;
    };
    "/api/v1/me/question-suggestions/{suggestion_id}/withdraw/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post: operations["me_question_suggestions_withdraw"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/me/session/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * @description Who is signed in, for the site header (003a): 200 with `user: null` for visitors.
         *
         *     allauth's session endpoint answers 401 for anonymous visitors, which every page view logged as a
         *     browser console error; this one is the header's cheap, always-200 check. Never cached.
         */
        get: operations["me_session"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/me/telegram/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** @description The member's connection: read it, switch updates, disconnect. */
        get: operations["me_telegram_retrieve"];
        put?: never;
        post?: never;
        /** @description The member's connection: read it, switch updates, disconnect. */
        delete: operations["me_telegram_destroy"];
        options?: never;
        head?: never;
        /** @description The member's connection: read it, switch updates, disconnect. */
        patch: operations["me_telegram_update"];
        trace?: never;
    };
    "/api/v1/me/telegram/code/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** @description A one-time link that opens the bot; needs the member's tick (FR-004). */
        post: operations["me_telegram_code_create"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/me/telegram/groups/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** @description The groups and channels this member may join (slice 021, contracts/me-telegram-groups.md). */
        get: operations["me_telegram_groups_list"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/questions/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["questions_list"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/questions/{slug}/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["questions_detail"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/questions/similar/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * @description Answered Questions like the one being typed on /answers/ask (slice 010 US4, FR-017, FR-018).
         *     A POST so the draft never appears in a URL or access log; it is not stored, logged or cached.
         */
        post: operations["questions_similar"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/redirects/resolve/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** @description Old path → current path, asked by the web only after a 404 (research R11). */
        get: operations["redirects_resolve"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/search/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["search_preview"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/search/{kind}/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["search_kind"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/seo/sitemap/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["seo_sitemap"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/seo/sitemap/{section}/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["seo_sitemap_section"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/setu/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** @description Never cached, and every change counts against one limit per person. */
        get: operations["setu_retrieve"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/setu/applications/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** @description Never cached, and every change counts against one limit per person. */
        post: operations["setu_applications_create"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/setu/applications/{slug}/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** @description The applicant's own application, until it is approved. */
        get: operations["setu_applications_retrieve"];
        /** @description The applicant's own application, until it is approved. */
        put: operations["setu_applications_update"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/setu/centre/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** @description Shreeji Tutorials' own centre while it is open (slice 026c); 404 otherwise. */
        get: operations["setu_centre_retrieve"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/setu/code/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** @description Never cached, and every change counts against one limit per person. */
        post: operations["setu_code_create"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/setu/code/check/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** @description Never cached, and every change counts against one limit per person. */
        post: operations["setu_code_check"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/setu/institutes/{slug}/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** @description The one address that answers before the gate, with the gate's name in it. */
        get: operations["setu_institutes_retrieve"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        /** @description The one address that answers before the gate, with the gate's name in it. */
        patch: operations["setu_institutes_update"];
        trace?: never;
    };
    "/api/v1/setu/institutes/{slug}/batches/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** @description Order of refusals: not one of its people 404 · gate 403 · role 403 · paused 409. */
        get: operations["setu_batches_list"];
        put?: never;
        /** @description Order of refusals: not one of its people 404 · gate 403 · role 403 · paused 409. */
        post: operations["setu_batches_create"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/setu/institutes/{slug}/batches/{id}/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post?: never;
        /** @description Order of refusals: not one of its people 404 · gate 403 · role 403 · paused 409. */
        delete: operations["setu_batches_destroy"];
        options?: never;
        head?: never;
        /** @description Order of refusals: not one of its people 404 · gate 403 · role 403 · paused 409. */
        patch: operations["setu_batches_update"];
        trace?: never;
    };
    "/api/v1/setu/institutes/{slug}/batches/{id}/attendance.csv": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** @description One month of a batch as rows for Excel: P, A or empty; written down for the heads. */
        get: operations["setu_attendance_download"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/setu/institutes/{slug}/batches/{id}/attendance.pdf": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** @description Order of refusals: not one of its people 404 · gate 403 · role 403 · paused 409. */
        get: operations["setu_attendance_pdf"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/setu/institutes/{slug}/batches/{id}/cards/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** @description `batches/{id}/cards/`: a new card for every active student, on A4 sheets to cut (R7). */
        post: operations["setu_batches_cards"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/setu/institutes/{slug}/batches/{id}/days/{day}/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** @description Order of refusals: not one of its people 404 · gate 403 · role 403 · paused 409. */
        get: operations["setu_day_retrieve"];
        /** @description Order of refusals: not one of its people 404 · gate 403 · role 403 · paused 409. */
        put: operations["setu_day_save"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/setu/institutes/{slug}/batches/{id}/days/{day}/log/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** @description Order of refusals: not one of its people 404 · gate 403 · role 403 · paused 409. */
        get: operations["setu_day_log"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/setu/institutes/{slug}/batches/{id}/photos/{paper}/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** @description Order of refusals: not one of its people 404 · gate 403 · role 403 · paused 409. */
        get: operations["setu_batches_photo"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/setu/institutes/{slug}/batches/{id}/students/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** @description Order of refusals: not one of its people 404 · gate 403 · role 403 · paused 409. */
        get: operations["setu_batches_students"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/setu/institutes/{slug}/courses/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** @description Order of refusals: not one of its people 404 · gate 403 · role 403 · paused 409. */
        get: operations["setu_courses_list"];
        put?: never;
        /** @description Order of refusals: not one of its people 404 · gate 403 · role 403 · paused 409. */
        post: operations["setu_courses_create"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/setu/institutes/{slug}/courses/{id}/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post?: never;
        /** @description Order of refusals: not one of its people 404 · gate 403 · role 403 · paused 409. */
        delete: operations["setu_courses_destroy"];
        options?: never;
        head?: never;
        /** @description Order of refusals: not one of its people 404 · gate 403 · role 403 · paused 409. */
        patch: operations["setu_courses_update"];
        trace?: never;
    };
    "/api/v1/setu/institutes/{slug}/documents/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** @description Order of refusals: not one of its people 404 · gate 403 · role 403 · paused 409. */
        get: operations["setu_documents_list"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/setu/institutes/{slug}/documents/{id}.pdf": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** @description Order of refusals: not one of its people 404 · gate 403 · role 403 · paused 409. */
        get: operations["setu_documents_pdf"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/setu/institutes/{slug}/documents/{id}/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** @description Order of refusals: not one of its people 404 · gate 403 · role 403 · paused 409. */
        get: operations["setu_documents_retrieve"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/setu/institutes/{slug}/documents/{id}/cancel/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** @description Order of refusals: not one of its people 404 · gate 403 · role 403 · paused 409. */
        post: operations["setu_documents_cancel"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/setu/institutes/{slug}/documents/receipts/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** @description Order of refusals: not one of its people 404 · gate 403 · role 403 · paused 409. */
        post: operations["setu_receipts_create"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/setu/institutes/{slug}/documents/settings/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** @description Order of refusals: not one of its people 404 · gate 403 · role 403 · paused 409. */
        get: operations["setu_documents_settings"];
        /** @description Order of refusals: not one of its people 404 · gate 403 · role 403 · paused 409. */
        put: operations["setu_documents_settings_update"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/setu/institutes/{slug}/form.pdf": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** @description The empty form, to fill in by hand. */
        get: operations["setu_form_pdf"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/setu/institutes/{slug}/form/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** @description Order of refusals: not one of its people 404 · gate 403 · role 403 · paused 409. */
        get: operations["setu_form_retrieve"];
        /** @description Order of refusals: not one of its people 404 · gate 403 · role 403 · paused 409. */
        put: operations["setu_form_update"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/setu/institutes/{slug}/invites/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** @description Order of refusals: not one of its people 404 · gate 403 · role 403 · paused 409. */
        get: operations["setu_invites_list"];
        put?: never;
        /** @description Order of refusals: not one of its people 404 · gate 403 · role 403 · paused 409. */
        post: operations["setu_invites_create"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/setu/institutes/{slug}/invites/{id}/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post?: never;
        /** @description Order of refusals: not one of its people 404 · gate 403 · role 403 · paused 409. */
        delete: operations["setu_invites_destroy"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/setu/institutes/{slug}/page/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** @description Order of refusals: not one of its people 404 · gate 403 · role 403 · paused 409. */
        get: operations["setu_page_retrieve"];
        /** @description Saved for its people only. A page that waited has to be sent again. */
        put: operations["setu_page_update"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/setu/institutes/{slug}/page/pictures/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** @description Kept for a day, or as long as the saved page names it. */
        post: operations["setu_page_pictures_create"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/setu/institutes/{slug}/page/pictures/{id}/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** @description Order of refusals: not one of its people 404 · gate 403 · role 403 · paused 409. */
        get: operations["setu_page_pictures_retrieve"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/setu/institutes/{slug}/page/send/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** @description Order of refusals: not one of its people 404 · gate 403 · role 403 · paused 409. */
        post: operations["setu_page_send"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/setu/institutes/{slug}/people/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** @description Order of refusals: not one of its people 404 · gate 403 · role 403 · paused 409. */
        get: operations["setu_people_list"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/setu/institutes/{slug}/people/{id}/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post?: never;
        /** @description A head takes somebody out; anybody can leave, in a paused institute too. */
        delete: operations["setu_people_destroy"];
        options?: never;
        head?: never;
        /** @description Order of refusals: not one of its people 404 · gate 403 · role 403 · paused 409. */
        patch: operations["setu_people_update"];
        trace?: never;
    };
    "/api/v1/setu/institutes/{slug}/receipts.csv": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** @description Receipts as rows for Excel; each download is written down for the heads. */
        get: operations["setu_receipts_download"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/setu/institutes/{slug}/records/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** @description Order of refusals: not one of its people 404 · gate 403 · role 403 · paused 409. */
        get: operations["setu_records_list"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/setu/institutes/{slug}/registrations/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** @description Without `status`: everything undecided, the forgotten ones first. */
        get: operations["setu_registrations_list"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/setu/institutes/{slug}/registrations/{id}/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** @description Order of refusals: not one of its people 404 · gate 403 · role 403 · paused 409. */
        get: operations["setu_registrations_retrieve"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/setu/institutes/{slug}/registrations/{id}/accept/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** @description Order of refusals: not one of its people 404 · gate 403 · role 403 · paused 409. */
        post: operations["setu_registrations_accept"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/setu/institutes/{slug}/registrations/{id}/contact/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** @description Order of refusals: not one of its people 404 · gate 403 · role 403 · paused 409. */
        post: operations["setu_registrations_contact"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/setu/institutes/{slug}/registrations/{id}/decline/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** @description Order of refusals: not one of its people 404 · gate 403 · role 403 · paused 409. */
        post: operations["setu_registrations_decline"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/setu/institutes/{slug}/registrations/{id}/waiting/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** @description Order of refusals: not one of its people 404 · gate 403 · role 403 · paused 409. */
        post: operations["setu_registrations_waiting"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/setu/institutes/{slug}/students.csv": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** @description All students as a file for Excel; each download is written down for the heads. */
        get: operations["setu_students_download"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/setu/institutes/{slug}/students/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** @description Order of refusals: not one of its people 404 · gate 403 · role 403 · paused 409. */
        get: operations["setu_students_list"];
        put?: never;
        /** @description Order of refusals: not one of its people 404 · gate 403 · role 403 · paused 409. */
        post: operations["setu_students_create"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/setu/institutes/{slug}/students/{id}/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** @description Order of refusals: not one of its people 404 · gate 403 · role 403 · paused 409. */
        get: operations["setu_students_retrieve"];
        put?: never;
        post?: never;
        /** @description Order of refusals: not one of its people 404 · gate 403 · role 403 · paused 409. */
        delete: operations["setu_students_destroy"];
        options?: never;
        head?: never;
        /** @description Order of refusals: not one of its people 404 · gate 403 · role 403 · paused 409. */
        patch: operations["setu_students_update"];
        trace?: never;
    };
    "/api/v1/setu/institutes/{slug}/students/{id}/access/{access}/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post?: never;
        /** @description Order of refusals: not one of its people 404 · gate 403 · role 403 · paused 409. */
        delete: operations["setu_students_disconnect"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/setu/institutes/{slug}/students/{id}/documents/admission/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** @description `students/{id}/documents/{kind}/`: a letter or a card for one student (slice 026 US4). */
        post: operations["setu_students_admission_create"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/setu/institutes/{slug}/students/{id}/documents/card/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** @description `students/{id}/documents/{kind}/`: a letter or a card for one student (slice 026 US4). */
        post: operations["setu_students_card_create"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/setu/institutes/{slug}/students/{id}/documents/studies/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** @description `students/{id}/documents/{kind}/`: a letter or a card for one student (slice 026 US4). */
        post: operations["setu_students_studies_create"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/setu/institutes/{slug}/students/{id}/form.pdf": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** @description Order of refusals: not one of its people 404 · gate 403 · role 403 · paused 409. */
        get: operations["setu_students_form"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/setu/institutes/{slug}/students/{id}/log/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** @description Order of refusals: not one of its people 404 · gate 403 · role 403 · paused 409. */
        get: operations["setu_students_log"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/setu/institutes/{slug}/students/{id}/papers/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** @description Order of refusals: not one of its people 404 · gate 403 · role 403 · paused 409. */
        post: operations["setu_students_papers_create"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/setu/institutes/{slug}/students/{id}/papers/{paper}/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** @description Order of refusals: not one of its people 404 · gate 403 · role 403 · paused 409. */
        get: operations["setu_students_papers_retrieve"];
        put?: never;
        post?: never;
        /** @description Order of refusals: not one of its people 404 · gate 403 · role 403 · paused 409. */
        delete: operations["setu_students_papers_destroy"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/setu/institutes/{slug}/students/{id}/slip/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** @description The only time the code is shown. The slip before it stops working. */
        post: operations["setu_students_slip"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/setu/institutes/{slug}/today/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** @description Order of refusals: not one of its people 404 · gate 403 · role 403 · paused 409. */
        get: operations["setu_today"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/setu/invites/{token}/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** @description Never cached, and every change counts against one limit per person. */
        get: operations["setu_invitation_retrieve"];
        put?: never;
        /** @description Never cached, and every change counts against one limit per person. */
        post: operations["setu_invitation_accept"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/setu/join/{code}/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** @description A joining slip. Looking at one counts too, so nobody can try out codes. */
        get: operations["setu_join_retrieve"];
        put?: never;
        /** @description A joining slip. Looking at one counts too, so nobody can try out codes. */
        post: operations["setu_join_create"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/setu/my/registrations/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** @description What became a student is in `my/students/` and isn't repeated here. */
        get: operations["setu_my_registrations_list"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/setu/my/registrations/{id}/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** @description Never cached, and every change counts against one limit per person. */
        get: operations["setu_my_registrations_retrieve"];
        /** @description Never cached, and every change counts against one limit per person. */
        put: operations["setu_my_registrations_update"];
        post?: never;
        /** @description Never cached, and every change counts against one limit per person. */
        delete: operations["setu_my_registrations_destroy"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/setu/my/students/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** @description Never cached, and every change counts against one limit per person. */
        get: operations["setu_my_students_list"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/setu/my/students/{id}/documents/{doc}.pdf": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** @description A paper of one's own student, for the family (slice 026 FR-010). */
        get: operations["setu_my_document_pdf"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/setu/open/{slug}/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** @description Never cached, and every change counts against one limit per person. */
        get: operations["setu_open_retrieve"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/setu/open/{slug}/pictures/{id}/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** @description Of the published page only. A picture never changes under its number. */
        get: operations["setu_open_picture"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/setu/open/{slug}/registrations/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** @description Never cached, and every change counts against one limit per person. */
        post: operations["setu_open_register"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/share-events/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** @description Record one share (FR-013 to FR-015). Anyone may call it; nothing about them is stored. */
        post: operations["share_events_create"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/subjects/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["subjects_list"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/subjects/{slug}/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get: operations["subjects_detail"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/videos/{id}/retry/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Process a failed video again (or re-process a ready one) */
        post: operations["videos_retry"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/videos/{id}/status/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Processing status of a video (staff; polled by the admin) */
        get: operations["videos_status"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/videos/embed/{token}/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Playable video for the embed page (published content only)
         * @description Public: the playable of a video used by published content (block, trailer, lesson).
         */
        get: operations["videos_embed"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/videos/upload-tickets/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Authorise one resumable video upload (staff) */
        post: operations["videos_upload_ticket"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/videos/uploads/{upload_id}/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** The video created from a finished upload (staff; 404 until it exists) */
        get: operations["videos_by_upload"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/videos/youtube/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Add a YouTube video to the library (staff); ready at once */
        post: operations["videos_add_youtube"];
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
        Accepted: {
            slug: string;
        };
        Access: {
            email: string;
            id: number;
            name: string;
            relation: components["schemas"]["StudentRelationEnum"];
        };
        /** @description A filled-in form: from the website, or at the counter. */
        AddRequest: {
            /** @default false */
            agreed: boolean;
            answers: {
                [key: string]: unknown;
            };
            batch?: number | null;
            course: number;
            /** @default false */
            full_ok: boolean;
            /** @default hi */
            language: components["schemas"]["LanguageEnum"];
        };
        Announcement: {
            dismissible: boolean;
            /** Format: date-time */
            ends_at: string;
            /** @description Dismissal key; changes when the announcement is edited */
            id: string;
            level: components["schemas"]["AnnouncementLevelEnum"];
            link: components["schemas"]["Link"] | null;
            message: string;
        };
        AnnouncementBlock: {
            dismissible: boolean;
            /** @enum {string} */
            level: "info" | "success" | "urgent";
            link: components["schemas"]["Link"] | null;
            message: string;
            options: components["schemas"]["CommonOptions"];
        };
        /**
         * @description * `info` - info
         *     * `success` - success
         *     * `urgent` - urgent
         * @enum {string}
         */
        AnnouncementLevelEnum: "info" | "success" | "urgent";
        AnswersIndexPreview: {
            answers: components["schemas"]["AnswersPreview"];
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            kind: "answers_index";
        };
        /**
         * @description * `answers_index` - answers_index
         * @enum {string}
         */
        AnswersIndexPreviewKindEnum: "answers_index";
        AnswersPreview: {
            count: number;
            facets: components["schemas"]["QaFacets"];
            intro: components["schemas"]["PageBodyBlock"][];
            next_page: number | null;
            /** @description The Answers section page (018b) */
            page_id: number | null;
            results: components["schemas"]["QuestionCard"][];
            title: string;
        };
        Application: {
            address: string;
            city: string;
            kind: components["schemas"]["InstituteKindEnum"];
            name: string;
            phone: string;
            teaches: string;
        };
        /** @description What the form sends: multipart, the paper with it. A correction may leave the paper out. */
        ApplicationFormRequest: {
            address: string;
            city: string;
            kind: components["schemas"]["InstituteKindEnum"];
            name: string;
            /** Format: binary */
            paper?: string;
            phone: string;
            teaches: string;
        };
        Applied: {
            duration: string[];
            format: string[];
            language: string[];
            level: string[];
            /** @description The search words, trimmed (slice 010) */
            q: string;
            /**
             * @description `relevance` only with `q` (slice 010)
             *
             *     * `relevance` - relevance
             *     * `recommended` - recommended
             *     * `newest` - newest
             *     * `shortest` - shortest
             *     * `most_watched` - most_watched
             */
            sort: components["schemas"]["SortEnum"];
            subject: string[];
        };
        ArticleBodyBlock: {
            id: string;
            /** @enum {string} */
            type: "rich_text";
            value: components["schemas"]["RichTextBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "callout";
            value: components["schemas"]["CalloutBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "code";
            value: components["schemas"]["CodeBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "math";
            value: components["schemas"]["MathBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "table";
            value: components["schemas"]["TableBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "tabs";
            value: components["schemas"]["TabsBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "figure";
            value: components["schemas"]["FigureBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "video";
            value: components["schemas"]["VideoBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "quote";
            value: components["schemas"]["QuoteBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "downloads";
            value: components["schemas"]["DownloadsBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "faq";
            value: components["schemas"]["FaqBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "heading";
            value: components["schemas"]["HeadingBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "image_text";
            value: components["schemas"]["ImageTextBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "gallery";
            value: components["schemas"]["GalleryBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "columns";
            value: components["schemas"]["ColumnsBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "divider";
            value: components["schemas"]["DividerBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "cta_banner";
            value: components["schemas"]["CtaBannerBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "course_carousel";
            value: components["schemas"]["CourseCarouselBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "article_list";
            value: components["schemas"]["ArticleListBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "upi_donation";
            value: components["schemas"]["UpiDonationBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "button_row";
            value: components["schemas"]["ButtonRowBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "section";
            value: components["schemas"]["ArticleSectionBlock"];
        };
        ArticleCard: {
            authors: components["schemas"]["AuthorRef"][];
            category: components["schemas"]["NamedRef"] | null;
            cover: components["schemas"]["Image"] | null;
            dek: string;
            /** @description True when shown in its other language (show a language badge) */
            fallback: boolean;
            /**
             * Format: uuid
             * @description Shared by the article's language versions
             */
            key: string;
            /** @description Null below the site's threshold (006 FR-002) */
            like_count: number | null;
            /** @description Locale-free path, e.g. /blog/how-to-study */
            path: string;
            /** Format: date-time */
            published_at: string;
            reading_minutes: number;
            /**
             * @description The language of the version shown
             *
             *     * `en` - English
             *     * `hi` - हिन्दी
             */
            shown_language: components["schemas"]["LanguageEnum"];
            slug: string;
            title: string;
        };
        ArticleDetail: {
            allow_comments: boolean;
            authors: components["schemas"]["AuthorPublic"][];
            body: components["schemas"]["ArticleBodyBlock"][];
            category: components["schemas"]["NamedRef"] | null;
            cover: components["schemas"]["Image"] | null;
            dek: string;
            /** @description True when shown in its other language (show a language badge) */
            fallback: boolean;
            /**
             * Format: uuid
             * @description Shared by the article's language versions
             */
            key: string;
            /** @description Null below the site's threshold (006 FR-002) */
            like_count: number | null;
            original_language: components["schemas"]["LanguageEnum"];
            /** @description The Wagtail id of the page version shown (018b: Edit this page) */
            page_id: number;
            /** @description Locale-free path, e.g. /blog/how-to-study */
            path: string;
            /** Format: date-time */
            published_at: string;
            reading_minutes: number;
            related: components["schemas"]["ArticleCard"][];
            seo: components["schemas"]["Seo"];
            /**
             * @description The language of the version shown
             *
             *     * `en` - English
             *     * `hi` - हिन्दी
             */
            shown_language: components["schemas"]["LanguageEnum"];
            slug: string;
            tags: components["schemas"]["NamedRef"][];
            title: string;
            toc: components["schemas"]["TocEntry"][];
            translations: components["schemas"]["TranslationLink"][];
            /** Format: date-time */
            updated_at: string | null;
        };
        ArticleList: {
            count: number;
            filter: components["schemas"]["ListFilter"] | null;
            page: number;
            pages: number;
            results: components["schemas"]["ArticleCard"][];
        };
        ArticleListBlock: {
            /** @description Article slugs */
            articles: string[];
            cards: components["schemas"]["ArticleCard"][];
            /** @description Category slug */
            category: string | null;
            count: number;
            heading: string;
            /** @enum {string} */
            layout: "grid" | "list";
            /** @description Locale-less list path */
            more_href: string | null;
            more_link: boolean;
            options: components["schemas"]["CommonOptions"];
            /** @enum {string} */
            source: "latest" | "category" | "tag" | "manual";
            /** @description Tag slug */
            tag: string | null;
        };
        ArticlePreview: {
            article: components["schemas"]["ArticleDetail"];
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            kind: "article";
        };
        /**
         * @description * `article` - article
         * @enum {string}
         */
        ArticlePreviewKindEnum: "article";
        ArticleSectionBlock: {
            /** @enum {string} */
            align: "start" | "center" | "end";
            background: components["schemas"]["Image"] | null;
            columns: components["schemas"]["ArticleSectionColumn"][];
            heading: components["schemas"]["SectionHeading"] | null;
            /** @enum {string} */
            layout: "1" | "1-1" | "2-1" | "1-2" | "1-1-1" | "1-1-1-1";
            options: components["schemas"]["CommonOptions"];
        };
        ArticleSectionColumn: {
            blocks: ({
                id: string;
                /** @enum {string} */
                type: "rich_text";
                value: components["schemas"]["RichTextBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "callout";
                value: components["schemas"]["CalloutBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "code";
                value: components["schemas"]["CodeBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "math";
                value: components["schemas"]["MathBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "table";
                value: components["schemas"]["TableBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "tabs";
                value: components["schemas"]["TabsBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "figure";
                value: components["schemas"]["FigureBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "video";
                value: components["schemas"]["VideoBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "quote";
                value: components["schemas"]["QuoteBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "downloads";
                value: components["schemas"]["DownloadsBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "faq";
                value: components["schemas"]["FaqBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "heading";
                value: components["schemas"]["HeadingBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "image_text";
                value: components["schemas"]["ImageTextBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "gallery";
                value: components["schemas"]["GalleryBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "divider";
                value: components["schemas"]["DividerBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "cta_banner";
                value: components["schemas"]["CtaBannerBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "course_carousel";
                value: components["schemas"]["CourseCarouselBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "article_list";
                value: components["schemas"]["ArticleListBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "upi_donation";
                value: components["schemas"]["UpiDonationBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "button_row";
                value: components["schemas"]["ButtonRowBlock"];
            })[];
        };
        AuthorPublic: {
            bio: string;
            name: string;
            photo: components["schemas"]["Image"] | null;
            slug: string;
        };
        AuthorRef: {
            name: string;
            photo: components["schemas"]["Image"] | null;
            slug: string;
        };
        AvatarUploadRequest: {
            /** Format: binary */
            file: string;
        };
        Batch: {
            closed: boolean;
            course: number;
            course_name: string;
            days: number[];
            /** Format: time */
            ends: string;
            id: number;
            name: string;
            room: string;
            seats: number;
            /** Format: time */
            starts: string;
            taken: number;
            teacher: components["schemas"]["Teacher"] | null;
        };
        BatchWriteRequest: {
            closed?: boolean;
            course: number;
            days: number[];
            /** Format: time */
            ends: string;
            name: string;
            room?: string;
            seats: number;
            /** Format: time */
            starts: string;
            teacher?: number | null;
        };
        Blog: {
            categories: components["schemas"]["CountedRef"][];
            featured: components["schemas"]["ArticleCard"] | null;
            feed_url: string;
            intro: components["schemas"]["PageBodyBlock"][];
            /** @description The Wagtail id of the page version shown (018b: Edit this page) */
            page_id: number;
            seo: components["schemas"]["Seo"];
            tags: components["schemas"]["CountedRef"][];
            title: string;
            translations: components["schemas"]["TranslationLink"][];
        };
        ButtonRowBlock: {
            /** @enum {string} */
            align: "start" | "center" | "end";
            buttons: components["schemas"]["Cta"][];
            options: components["schemas"]["CommonOptions"];
        };
        CalloutBlock: {
            /** @description Sanitised HTML */
            body: string;
            /** @enum {string} */
            kind: "note" | "tip" | "warning" | "important" | "exam-tip";
            options: components["schemas"]["CommonOptions"];
            title: string;
        };
        CancelRequest: {
            reason: string;
        };
        CaptionTrack: {
            /** @description Language name in the requested locale */
            label: string;
            language: string;
            src: string;
        };
        CardsWriteRequest: {
            language: components["schemas"]["LanguageEnum"];
            /**
             * Format: date
             * @description Default: 31 March
             */
            valid_until?: string;
        };
        Catalog: {
            /** @description The recognised filters (unknown values are dropped) */
            applied: components["schemas"]["Applied"];
            count: number;
            facets: components["schemas"]["Facets"];
            next_page: number | null;
            page: number;
            /** @description The courses section page (018b) */
            page_id: number | null;
            results: components["schemas"]["CourseCard"][];
        };
        CatalogPreview: {
            /** @description The recognised filters (unknown values are dropped) */
            applied: components["schemas"]["Applied"];
            count: number;
            facets: components["schemas"]["Facets"];
            intro: components["schemas"]["PageBodyBlock"][];
            next_page: number | null;
            page: number;
            /** @description The courses section page (018b) */
            page_id: number | null;
            results: components["schemas"]["CourseCard"][];
            title: string;
        };
        CatalogRows: {
            featured: components["schemas"]["CourseCard"][];
            paths: components["schemas"]["PathCard"][];
            subjects: components["schemas"]["SubjectRow"][];
        };
        /** @description Shreeji Tutorials' own centre, for the door on /institute (slice 026c). */
        Centre: {
            name: string;
            /** @description Its form takes registrations now */
            registration_open: boolean;
            slug: string;
        };
        Chapter: {
            /**
             * @description The language of the version shown (slice 018d: the other one when this is missing)
             *
             *     * `en` - English
             *     * `hi` - हिन्दी
             */
            content_locale: components["schemas"]["LanguageEnum"];
            fallback: boolean;
            lessons: components["schemas"]["LessonRef"][];
            slug: string;
            summary: string;
            title: string;
        };
        ChapterRef: {
            /**
             * @description The language of the version shown (slice 018d: the other one when this is missing)
             *
             *     * `en` - English
             *     * `hi` - हिन्दी
             */
            content_locale: components["schemas"]["LanguageEnum"];
            slug: string;
            title: string;
        };
        /** @description The public check of a printed paper (slice 026 research R3): five facts, never a person. */
        Check: {
            /** Format: date */
            cancelled_on: string | null;
            /** Format: date */
            date: string;
            /** @description Who issued it: a name only */
            issuer: string;
            /** @description receipt, admission, studies, card; later more */
            kind: string;
            number: string;
            valid: boolean;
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
        /** @description What a teacher sees of a student. Never a phone or an address (research R13). */
        Classmate: {
            name: string;
            number: string;
            /** @description For `batches/{id}/photos/{photo}/` */
            photo: number | null;
        };
        CmsPage: {
            body: components["schemas"]["PageBodyBlock"][];
            /**
             * @description The language of the content
             *
             *     * `en` - English
             *     * `hi` - हिन्दी
             */
            content_locale: components["schemas"]["LanguageEnum"];
            /** @description True when the requested translation is missing */
            fallback: boolean;
            id: number;
            /** @description Institute pages only (slice 017); null elsewhere */
            institute: components["schemas"]["PartnerInstitute"] | null;
            /** Format: date-time */
            last_published_at: string | null;
            legal: components["schemas"]["LegalInfo"] | null;
            /**
             * @description The requested language
             *
             *     * `en` - English
             *     * `hi` - हिन्दी
             */
            locale: components["schemas"]["LanguageEnum"];
            /** @description The Wagtail id of the page version shown (018b: Edit this page) */
            page_id: number;
            page_type: components["schemas"]["PageTypeEnum"];
            path: string;
            seo: components["schemas"]["Seo"];
            title: string;
            translations: components["schemas"]["TranslationLink"][];
        };
        CodeBlock: {
            code: string;
            filename: string;
            highlight: number[];
            highlight_lines: string;
            /** @enum {string} */
            language: "text" | "python" | "javascript" | "typescript" | "html" | "css" | "java" | "c" | "cpp" | "csharp" | "php" | "sql" | "bash" | "json" | "yaml" | "go" | "kotlin" | "swift" | "ruby" | "rust";
            lines: {
                /** @description Token class: k s c n o f v t p, or empty */
                c: string;
                t: string;
            }[][];
            options: components["schemas"]["CommonOptions"];
        };
        Column: {
            blocks: ({
                id: string;
                /** @enum {string} */
                type: "rich_text";
                value: components["schemas"]["RichTextBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "heading";
                value: components["schemas"]["HeadingBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "callout";
                value: components["schemas"]["CalloutBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "quote";
                value: components["schemas"]["QuoteBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "video";
                value: components["schemas"]["VideoBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "image_text";
                value: components["schemas"]["ImageTextBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "figure";
                value: components["schemas"]["FigureBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "code";
                value: components["schemas"]["CodeBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "math";
                value: components["schemas"]["MathBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "table";
                value: components["schemas"]["TableBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "downloads";
                value: components["schemas"]["DownloadsBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "button_row";
                value: components["schemas"]["ButtonRowBlock"];
            })[];
        };
        ColumnsBlock: {
            columns: components["schemas"]["Column"][];
            options: components["schemas"]["CommonOptions"];
            /** @enum {string} */
            ratio: "1-1" | "2-1" | "1-2" | "1-1-1";
        };
        Comment: {
            author: components["schemas"]["CommentAuthor"] | null;
            /** Format: date-time */
            created_at: string;
            edited: boolean;
            id: number;
            is_instructor_answer: boolean;
            is_pinned: boolean;
            parent: number | null;
            replies: components["schemas"]["Comment"][];
            reply_count: number;
            status: components["schemas"]["CommentStatusEnum"];
            text: string | null;
            viewer: components["schemas"]["CommentViewer"];
        };
        CommentAuthor: {
            is_instructor: boolean;
            /** @description Null: show the word for a learner */
            name: string | null;
        };
        CommentCreateRequest: {
            parent?: number | null;
            /** @description 1-2000 */
            text: string;
        };
        CommentPage: {
            next: string | null;
            pinned: components["schemas"]["Comment"] | null;
            results: components["schemas"]["Comment"][];
        };
        CommentReportRequest: {
            note?: string;
            reason: components["schemas"]["ReportReasonEnum"];
        };
        /**
         * @description * `visible` - visible
         *     * `held` - held
         *     * `hidden` - hidden
         *     * `placeholder_deleted` - placeholder_deleted
         *     * `placeholder_removed` - placeholder_removed
         * @enum {string}
         */
        CommentStatusEnum: "visible" | "held" | "hidden" | "placeholder_deleted" | "placeholder_removed";
        CommentViewer: {
            can_delete: boolean;
            can_edit: boolean;
            can_moderate: boolean;
            can_report: boolean;
            /** Format: date-time */
            editable_until: string | null;
            mine: boolean;
            reported: boolean;
        };
        CommonOptions: {
            anchor_id: string;
            /** @enum {string} */
            spacing: "none" | "sm" | "md" | "lg" | "xl";
            /** @enum {string} */
            theme: "default" | "muted" | "brand" | "accent" | "dark" | "gradient";
            /** @enum {string} */
            visible_on: "all" | "desktop" | "mobile";
            /** @enum {string} */
            width: "narrow" | "default" | "wide" | "full-bleed";
        };
        /**
         * @description * `given` - Given
         *     * `withdrawn` - Withdrawn
         * @enum {string}
         */
        ConsentActionEnum: "given" | "withdrawn";
        ConsentRecord: {
            readonly action: components["schemas"]["ConsentActionEnum"];
            /** Format: date-time */
            readonly granted_at: string;
            readonly privacy_version: string;
            readonly purpose: components["schemas"]["PurposeEnum"];
            readonly source: components["schemas"]["SourceEnum"];
            readonly terms_version: string;
            readonly text_version: string;
        };
        ContactMapBlock: {
            heading: string;
            institute: components["schemas"]["PartnerInstitute"] | null;
            options: components["schemas"]["CommonOptions"];
            show_directions: boolean;
            show_hours: boolean;
        };
        /**
         * @description * `course` - Course
         *     * `lesson` - Lesson
         *     * `question` - Question
         *     * `path` - Learning path
         *     * `article` - Article
         * @enum {string}
         */
        ContentKindEnum: "course" | "lesson" | "question" | "path" | "article";
        /**
         * @description * `en` - English
         *     * `hi` - Hindi
         *     * `bilingual` - Bilingual
         * @enum {string}
         */
        ContentLanguageEnum: "en" | "hi" | "bilingual";
        ContinueLearningBlock: {
            heading: string;
            options: components["schemas"]["CommonOptions"];
        };
        ContinuePath: {
            /** Format: uuid */
            key: string;
            path: string;
        };
        CountedRef: {
            count: number;
            name: string;
            slug: string;
        };
        Course: {
            about?: string;
            readonly id: number;
            in_form?: boolean;
            name: string;
            subjects?: string[];
        };
        CourseAboutBlock: {
            id: string;
            /** @enum {string} */
            type: "rich_text";
            value: components["schemas"]["RichTextBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "callout";
            value: components["schemas"]["CalloutBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "code";
            value: components["schemas"]["CodeBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "math";
            value: components["schemas"]["MathBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "table";
            value: components["schemas"]["TableBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "tabs";
            value: components["schemas"]["TabsBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "figure";
            value: components["schemas"]["FigureBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "video";
            value: components["schemas"]["VideoBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "quote";
            value: components["schemas"]["QuoteBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "downloads";
            value: components["schemas"]["DownloadsBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "faq";
            value: components["schemas"]["FaqBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "heading";
            value: components["schemas"]["HeadingBlock"];
        };
        CourseCard: {
            content_language: components["schemas"]["ContentLanguageEnum"];
            /**
             * @description The language of the version shown (slice 018d: the other one when this is missing)
             *
             *     * `en` - English
             *     * `hi` - हिन्दी
             */
            content_locale: components["schemas"]["LanguageEnum"];
            cover: components["schemas"]["Image"] | null;
            fallback: boolean;
            featured: boolean;
            format: components["schemas"]["CourseFormatEnum"];
            instructors: string[];
            /**
             * Format: uuid
             * @description Stable across renames and language versions
             */
            key: string;
            lesson_count: number;
            level: components["schemas"]["CourseLevelEnum"];
            /** @description Null below the site's threshold (006 FR-002) */
            like_count: number | null;
            /** @description Locale-free path, e.g. /courses/algebra */
            path: string;
            short_description: string;
            slug: string;
            subject: components["schemas"]["SubjectRef"];
            subtitle: string;
            title: string;
            total_minutes: number;
        };
        CourseCarouselBlock: {
            /** @enum {string} */
            card_size: "s" | "m" | "l";
            cards: components["schemas"]["CourseCard"][];
            /** @description Course slugs */
            courses: string[];
            heading: string;
            limit: number;
            options: components["schemas"]["CommonOptions"];
            see_all: boolean;
            see_all_href: string | null;
            /** @enum {string} */
            source: "featured" | "newest" | "subject" | "tag" | "manual";
            /** @description Subject slug */
            subject: string | null;
            /** @description Tag slug */
            tag: string | null;
        };
        CourseDetail: {
            about: components["schemas"]["CourseAboutBlock"][];
            audience: string[];
            chapters: components["schemas"]["Chapter"][];
            content_language: components["schemas"]["ContentLanguageEnum"];
            /**
             * @description The language of the version shown (slice 018d: the other one when this is missing)
             *
             *     * `en` - English
             *     * `hi` - हिन्दी
             */
            content_locale: components["schemas"]["LanguageEnum"];
            /** Format: date-time */
            content_updated_at: string | null;
            cover: components["schemas"]["Image"] | null;
            fallback: boolean;
            faq: components["schemas"]["FaqEntry"][];
            featured: boolean;
            first_lesson: components["schemas"]["LessonRef"] | null;
            format: components["schemas"]["CourseFormatEnum"];
            instructors: string[];
            instructors_full: components["schemas"]["Instructor"][];
            /**
             * Format: uuid
             * @description Stable across renames and language versions
             */
            key: string;
            lesson_count: number;
            level: components["schemas"]["CourseLevelEnum"];
            /** @description Null below the site's threshold (006 FR-002) */
            like_count: number | null;
            outcomes: string[];
            /** @description The Wagtail id of the page version shown (018b: Edit this page) */
            page_id: number;
            /** @description Locale-free path, e.g. /courses/algebra */
            path: string;
            paths: components["schemas"]["PathCard"][];
            prerequisites: string[];
            related: components["schemas"]["CourseCard"][];
            resources: components["schemas"]["DocumentRef"][];
            seo: components["schemas"]["CourseSeo"];
            short_description: string;
            slug: string;
            subject: components["schemas"]["SubjectRef"];
            subtitle: string;
            tags: components["schemas"]["TagRef"][];
            title: string;
            total_minutes: number;
            trailer: components["schemas"]["Trailer"] | null;
            translations: components["schemas"]["TranslationLink"][];
        };
        /**
         * @description * `series` - Series
         *     * `masterclass` - Masterclass
         *     * `text` - Text course
         * @enum {string}
         */
        CourseFormatEnum: "series" | "masterclass" | "text";
        /**
         * @description * `beginner` - Beginner
         *     * `intermediate` - Intermediate
         *     * `advanced` - Advanced
         *     * `all` - All levels
         * @enum {string}
         */
        CourseLevelEnum: "beginner" | "intermediate" | "advanced" | "all";
        CoursePaths: {
            course: string;
            /** Format: date-time */
            last_published_at: string | null;
            lessons: string[];
        };
        CoursePreview: {
            course: components["schemas"]["CourseDetail"];
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            kind: "course";
        };
        /**
         * @description * `course` - course
         * @enum {string}
         */
        CoursePreviewKindEnum: "course";
        CourseProgressDetail: {
            completed: number;
            /** Format: uuid */
            course_key: string;
            /** Format: date-time */
            last_touched_at: string | null;
            lessons: components["schemas"]["LessonState"][];
            percent: number;
            resume: components["schemas"]["ResumeLesson"] | null;
            /** @description This course is saved */
            saved: boolean;
            saved_lessons: string[];
            status: components["schemas"]["CourseProgressStatusEnum"];
            total: number;
        };
        /**
         * @description * `not_started` - not_started
         *     * `in_progress` - in_progress
         *     * `completed` - completed
         * @enum {string}
         */
        CourseProgressStatusEnum: "not_started" | "in_progress" | "completed";
        CourseProgressSummary: {
            completed: number;
            /** Format: uuid */
            course_key: string;
            /** Format: date-time */
            last_touched_at: string | null;
            percent: number;
            resume: components["schemas"]["ResumeLesson"] | null;
            status: components["schemas"]["CourseProgressStatusEnum"];
            total: number;
        };
        CourseRequest: {
            about?: string;
            in_form?: boolean;
            name: string;
            subjects?: string[];
        };
        CourseSeo: {
            description: string;
            image: components["schemas"]["Image"] | null;
            noindex: boolean;
            title: string;
        };
        CoursesIndexPreview: {
            catalog: components["schemas"]["CatalogPreview"];
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            kind: "courses_index";
        };
        /**
         * @description * `courses_index` - courses_index
         * @enum {string}
         */
        CoursesIndexPreviewKindEnum: "courses_index";
        Cta: {
            icon: ("arrow-right" | "external-link" | "download" | "play" | "whatsapp" | "phone" | "mail" | "map-pin" | "calendar" | "heart" | "book-open") | null;
            link: components["schemas"]["Link"];
            /** @enum {string} */
            size: "sm" | "md" | "lg";
            /** @enum {string} */
            style: "solid" | "outline" | "ghost" | "link";
        };
        CtaBannerBlock: {
            body: string;
            buttons: components["schemas"]["Cta"][];
            image: components["schemas"]["Image"] | null;
            options: components["schemas"]["CommonOptions"];
            title: string;
            /** @enum {string} */
            variant: "simple" | "with-image" | "gradient";
        };
        Cue: {
            /** Format: double */
            end: number;
            /** Format: double */
            start: number;
            text: string;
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
        Day: {
            batch: components["schemas"]["TodayBatch"];
            /** @description This person may no longer change the day */
            closed: boolean;
            /** Format: date */
            date: string;
            /** Format: date-time */
            saved_at: string | null;
            saved_by: string | null;
            students: components["schemas"]["DayLine"][];
        };
        DayLine: {
            id: number;
            name: string;
            number: string;
            photo: number | null;
            /** @description Null: not marked that day */
            present: boolean | null;
        };
        DayLog: {
            absent: number;
            /** Format: date-time */
            at: string;
            by: string | null;
            changed: string[];
        };
        DayWriteRequest: {
            absent: number[];
        };
        /**
         * @description * `duplicate` - Already answered
         *     * `out_of_scope` - Outside what we teach
         *     * `unclear` - Not clear enough
         *     * `other` - Other
         * @enum {string}
         */
        DeclineReasonEnum: "duplicate" | "out_of_scope" | "unclear" | "other";
        DeletionScheduled: {
            /** Format: date-time */
            deletion_scheduled_for: string;
        };
        DividerBlock: {
            options: components["schemas"]["CommonOptions"];
            /** @enum {string} */
            style: "line" | "dots" | "wave" | "space";
        };
        /** @description One line of the list. Never an amount: nothing to add up (FR-005). */
        Document: {
            cancelled: boolean;
            /** Format: date-time */
            cancelled_at: string | null;
            cancelled_by: string | null;
            /** @description As printed, for the check */
            code: string;
            /** Format: date */
            date: string;
            id: number;
            kind: components["schemas"]["DocumentKindEnum"];
            language: components["schemas"]["LanguageEnum"];
            /** Format: date-time */
            made_at: string;
            made_by: string | null;
            /** @description Received from, or the student */
            name: string;
            number: string;
            reason: string;
            student: number | null;
            /** @description What the paper prints, fixed when it was made */
            values: {
                [key: string]: unknown;
            };
        };
        /**
         * @description * `receipt` - Receipt
         *     * `admission` - Admission letter
         *     * `studies` - "Studies here" letter
         *     * `card` - Identity card
         * @enum {string}
         */
        DocumentKindEnum: "receipt" | "admission" | "studies" | "card";
        DocumentRef: {
            extension: string;
            size_bytes: number;
            title: string;
            /** @description Download URL (public content only) */
            url: string;
        };
        /** @description One line of the list. Never an amount: nothing to add up (FR-005). */
        DocumentRow: {
            cancelled: boolean;
            /** Format: date */
            date: string;
            id: number;
            kind: components["schemas"]["DocumentKindEnum"];
            /** @description Received from, or the student */
            name: string;
            number: string;
            student: number | null;
        };
        Documents: {
            pages: number;
            rows: components["schemas"]["DocumentRow"][];
        };
        DocumentSettings: {
            kinds: components["schemas"]["DocumentKindEnum"][];
            receipt_note: string;
            signer_name: string;
            signer_title: string;
        };
        DocumentSettingsRequest: {
            kinds: components["schemas"]["DocumentKindEnum"][];
            receipt_note: string;
            signer_name: string;
            signer_title: string;
        };
        DonationIntentCreated: {
            ok: boolean;
        };
        /** @description Everything is optional (FR-015). `website` is a bot trap the web keeps empty. */
        DonationIntentCreateRequest: {
            /**
             * Format: decimal
             * @description Rupees, more than 0, at most 10,00,000, up to 2 decimals
             */
            amount?: string | null;
            /** @default  */
            message: string;
            /** @default  */
            name: string;
            /** @default false */
            show_on_wall: boolean;
            /** @default  */
            utm_campaign: string;
            /** @default  */
            utm_medium: string;
            /** @default  */
            utm_source: string;
            /**
             * @description Leave empty
             * @default
             */
            website: string;
        };
        DonationIntentError: {
            code: components["schemas"]["DonationIntentErrorCodeEnum"];
            fields?: {
                [key: string]: string[];
            };
        };
        /**
         * @description * `invalid` - invalid
         *     * `rejected` - rejected
         * @enum {string}
         */
        DonationIntentErrorCodeEnum: "invalid" | "rejected";
        DownloadsBlock: {
            heading: string;
            items: components["schemas"]["DocumentRef"][];
            options: components["schemas"]["CommonOptions"];
        };
        EditLink: {
            edit_url: string;
        };
        EngagementError: {
            code: string;
            detail: string;
        };
        EngagementSummary: {
            can_moderate: boolean;
            comment_count: number;
            comments_open: boolean;
            /** @description Null below the site's threshold, for everyone */
            like_count: number | null;
            liked: boolean;
            /** @description How the signed-in viewer appears on comments; null = no name */
            your_name: string | null;
        };
        Error: {
            code: string;
            detail: string;
        };
        FacetOption: {
            /** @description Matches with every other facet applied */
            count: number;
            /** @description Subject name; other facets: the value (the UI translates it) */
            label: string;
            value: string;
        };
        Facets: {
            duration: components["schemas"]["FacetOption"][];
            format: components["schemas"]["FacetOption"][];
            language: components["schemas"]["FacetOption"][];
            level: components["schemas"]["FacetOption"][];
            subject: components["schemas"]["FacetOption"][];
        };
        FaqBlock: {
            faq_schema: boolean;
            heading: string;
            items: components["schemas"]["FaqItem"][];
            options: components["schemas"]["CommonOptions"];
        };
        FaqEntry: {
            /** @description Sanitised HTML */
            answer_html: string;
            question: string;
        };
        FaqItem: {
            /** @description Sanitised HTML */
            answer: string;
            question: string;
        };
        FeatureGridBlock: {
            /** @enum {string} */
            card_style: "elevated" | "outlined" | "plain";
            /** @enum {string} */
            columns: "2" | "3" | "4";
            heading: string;
            /** @enum {string} */
            heading_level: "h2" | "h3";
            items: components["schemas"]["FeatureItem"][];
            options: components["schemas"]["CommonOptions"];
            /** @enum {string} */
            style: "icon" | "image" | "numbered";
        };
        FeatureItem: {
            body: string;
            /** @enum {string} */
            icon: "award" | "book-open" | "calculator" | "circle-check" | "clock" | "globe" | "graduation-cap" | "heart-handshake" | "languages" | "laptop" | "layout-list" | "lightbulb" | "map-pin" | "message-circle" | "pencil" | "phone" | "rocket" | "shield-check" | "sparkles" | "star" | "target" | "trophy" | "users" | "video" | "";
            image: components["schemas"]["Image"] | null;
            link: components["schemas"]["Link"] | null;
            title: string;
        };
        Feed: {
            description: string;
            items: components["schemas"]["FeedItem"][];
            link: string;
            title: string;
        };
        FeedItem: {
            authors: string[];
            category: string;
            dek: string;
            /** @description Locale-prefixed path, e.g. /hi/blog/padhne-ki-aadat */
            link: string;
            /** Format: date-time */
            published_at: string;
            title: string;
        };
        FigureBlock: {
            caption: string;
            image: components["schemas"]["Image"];
            options: components["schemas"]["CommonOptions"];
        };
        Footer: {
            about: string;
            columns: components["schemas"]["FooterColumn"][];
            copyright: string;
        };
        FooterColumn: {
            links: components["schemas"]["Link"][];
            title: string;
        };
        Form: {
            agreement: components["schemas"]["Words"];
            can_hide: string[];
            /** @description With the hidden fields */
            everything: components["schemas"]["FormPart"][];
            hidden: string[];
            /** @description The form as people see it */
            parts: components["schemas"]["FormPart"][];
            questions: components["schemas"]["Question"][];
        };
        FormChoice: {
            label: components["schemas"]["Words"];
            value: string;
        };
        FormItem: {
            choices: components["schemas"]["FormChoice"][];
            key: string;
            kind: components["schemas"]["FormItemKindEnum"];
            label: components["schemas"]["Words"];
            max: number;
            required: boolean;
        };
        /**
         * @description * `text` - text
         *     * `long` - long
         *     * `date` - date
         *     * `phone` - phone
         *     * `choice` - choice
         *     * `yes_no` - yes_no
         * @enum {string}
         */
        FormItemKindEnum: "text" | "long" | "date" | "phone" | "choice" | "yes_no";
        FormPart: {
            items: components["schemas"]["FormItem"][];
            key: string;
            label: components["schemas"]["Words"];
        };
        /**
         * @description * `text` - text
         *     * `choice` - choice
         *     * `yes_no` - yes_no
         * @enum {string}
         */
        FormQuestionKindEnum: "text" | "choice" | "yes_no";
        FormWriteRequest: {
            hidden: string[];
            questions: components["schemas"]["QuestionRequest"][];
        };
        GalleryBlock: {
            heading: string;
            items: components["schemas"]["GalleryItem"][];
            options: components["schemas"]["CommonOptions"];
            /** @enum {string} */
            variant: "grid" | "masonry" | "lightbox";
        };
        GalleryItem: {
            caption: string;
            image: components["schemas"]["Image"];
        };
        GoalProgressBlock: {
            /** @enum {string} */
            card_style: "elevated" | "outlined" | "plain";
            goals: {
                current_paise: number;
                description: string;
                percent: number;
                reached: boolean;
                target_paise: number;
                title: string;
            }[];
            heading: string;
            options: components["schemas"]["CommonOptions"];
        };
        HeadingBlock: {
            /** @enum {string} */
            align: "start" | "center";
            eyebrow: string;
            /** @enum {string} */
            level: "h2" | "h3";
            options: components["schemas"]["CommonOptions"];
            subtitle: string;
            title: string;
        };
        HealthChecks: {
            cache: components["schemas"]["CheckResult"];
            database: components["schemas"]["CheckResult"];
            worker: components["schemas"]["CheckResult"];
        };
        HeroBlock: {
            eyebrow: string;
            image: components["schemas"]["Image"] | null;
            options: components["schemas"]["CommonOptions"];
            primary_cta: components["schemas"]["Cta"] | null;
            secondary_cta: components["schemas"]["Cta"] | null;
            subtitle: string;
            title: string;
            /** @enum {string} */
            variant: "centered" | "split-image" | "gradient-mesh";
        };
        Hours: {
            /** @description 24 h, Indian time (e.g. 20:00) */
            closes: string;
            /** @description ISO weekdays (Monday = 1), ascending; empty when not set */
            days: number[];
            /** @description 24 h, Indian time (e.g. 10:00) */
            opens: string;
        };
        /**
         * @description * `gpay` - gpay
         *     * `phonepe` - phonepe
         *     * `paytm` - paytm
         *     * `other` - other
         * @enum {string}
         */
        IdEnum: "gpay" | "phonepe" | "paytm" | "other";
        Image: {
            /** @description Empty for decorative images */
            alt: string;
            height: number;
            sources: {
                srcset: string;
                type: string;
            }[];
            src: string;
            width: number;
        };
        ImageTextBlock: {
            /** @description Sanitised HTML */
            body: string;
            cta: components["schemas"]["Cta"] | null;
            eyebrow: string;
            image: components["schemas"]["Image"];
            /** @enum {string} */
            image_position: "left" | "right";
            options: components["schemas"]["CommonOptions"];
            title: string;
        };
        /** @description With `gate` not `open`, the details are null: only what the gate's page needs. */
        Institute: {
            address: string | null;
            city: string | null;
            gate: components["schemas"]["InstituteGateEnum"];
            name: string;
            phone: string | null;
            reason: string;
            roles: components["schemas"]["InstituteRoleEnum"][];
            slug: string;
            status: components["schemas"]["InstituteStatusEnum"];
            teaches: string | null;
        };
        InstituteGalleryBlock: {
            /** @description Non-empty collections only, in this order: photos, work, films */
            collections: ({
                items: components["schemas"]["InstitutePhoto"][];
                /** @enum {string} */
                kind: "photos";
            } | {
                items: components["schemas"]["StudentWork"][];
                /** @enum {string} */
                kind: "work";
            } | {
                items: components["schemas"]["VideoBlock"][];
                /** @enum {string} */
                kind: "films";
            })[];
            count: number;
            /** @description The live gallery page's path; null on the gallery page itself */
            gallery_href: string | null;
            heading: string;
            options: components["schemas"]["CommonOptions"];
            /** @description Programs in the shown work, with counts; empty when fewer than two */
            programs: {
                count: number;
                key: string;
                label: string;
            }[];
        };
        /**
         * @description * `telegram` - telegram
         *     * `code` - code
         *     * `open` - open
         * @enum {string}
         */
        InstituteGateEnum: "telegram" | "code" | "open";
        /**
         * @description * `coaching` - Coaching institute
         *     * `school` - School
         *     * `college` - College
         * @enum {string}
         */
        InstituteKindEnum: "coaching" | "school" | "college";
        InstitutePhoto: {
            caption: string;
            image: components["schemas"]["Image"] | null;
        };
        /**
         * @description * `applied` - Applied
         *     * `corrected` - Corrected the application
         *     * `approved` - Approved
         *     * `declined` - Declined
         *     * `paused` - Paused
         *     * `resumed` - Opened again
         *     * `renamed` - Name changed
         *     * `head_link` - Link for a new head made
         *     * `invited` - Invitation made
         *     * `invite_withdrawn` - Invitation taken back
         *     * `joined` - Joined
         *     * `roles_changed` - Roles changed
         *     * `removed` - Removed
         *     * `left` - Left
         *     * `details_changed` - Details changed
         *     * `course_saved` - Course changed
         *     * `course_deleted` - Course deleted
         *     * `batch_saved` - Batch changed
         *     * `batch_deleted` - Batch deleted
         *     * `form_changed` - Registration form changed
         *     * `student_deleted` - Student deleted
         *     * `students_downloaded` - Student list downloaded
         *     * `page_sent` - Public page sent for the check
         *     * `page_published` - Public page published
         *     * `page_returned` - Public page sent back
         *     * `document_made` - Document made
         *     * `document_cancelled` - Document cancelled
         *     * `documents_set` - Document settings changed
         *     * `receipts_downloaded` - Receipt list downloaded
         *     * `attendance_downloaded` - Attendance downloaded
         *     * `brand_centre_set` - Marked as Shreeji Tutorials' own centre
         *     * `brand_centre_cleared` - No longer Shreeji Tutorials' own centre
         * @enum {string}
         */
        InstituteRecordEnum: "applied" | "corrected" | "approved" | "declined" | "paused" | "resumed" | "renamed" | "head_link" | "invited" | "invite_withdrawn" | "joined" | "roles_changed" | "removed" | "left" | "details_changed" | "course_saved" | "course_deleted" | "batch_saved" | "batch_deleted" | "form_changed" | "student_deleted" | "students_downloaded" | "page_sent" | "page_published" | "page_returned" | "document_made" | "document_cancelled" | "documents_set" | "receipts_downloaded" | "attendance_downloaded" | "brand_centre_set" | "brand_centre_cleared";
        /**
         * @description * `head` - Head
         *     * `front_desk` - Front desk
         *     * `page_manager` - Page manager
         *     * `teacher` - Teacher
         * @enum {string}
         */
        InstituteRoleEnum: "head" | "front_desk" | "page_manager" | "teacher";
        /**
         * @description * `waiting` - Waiting for you
         *     * `approved` - Open
         *     * `declined` - Declined
         *     * `paused` - Paused
         * @enum {string}
         */
        InstituteStatusEnum: "waiting" | "approved" | "declined" | "paused";
        Instructor: {
            bio: string;
            name: string;
            photo: components["schemas"]["Image"] | null;
            title: string;
        };
        InstructorSpotlightBlock: {
            /** @enum {string} */
            card_style: "elevated" | "outlined" | "plain";
            heading: string;
            instructors: {
                bio: string;
                name: string;
                photo: components["schemas"]["Image"] | null;
                title: string;
            }[];
            options: components["schemas"]["CommonOptions"];
            /** @enum {string} */
            source: "chosen" | "all";
            /** @enum {string} */
            variant: "single" | "grid";
        };
        /** @description What the person with the link reads before they accept. */
        Invitation: {
            city: string;
            institute: string;
            roles: components["schemas"]["InstituteRoleEnum"][];
        };
        Invite: {
            /** Format: date-time */
            expires_at: string;
            id: number;
            name: string;
            roles: components["schemas"]["InstituteRoleEnum"][];
        };
        InviteRequestRequest: {
            name: string;
            roles: components["schemas"]["InstituteRoleEnum"][];
        };
        /**
         * @description * `approval` - approval
         *     * `open` - open
         * @enum {string}
         */
        JoiningEnum: "approval" | "open";
        JoinRequest: {
            relation: components["schemas"]["StudentRelationEnum"];
        };
        /**
         * @description * `en` - English
         *     * `hi` - हिन्दी
         * @enum {string}
         */
        LanguageEnum: "en" | "hi";
        LearningCourse: {
            course: components["schemas"]["CourseCard"];
            progress: components["schemas"]["CourseProgressSummary"];
        };
        LearningCoursesPage: {
            count: number;
            next_page: number | null;
            page: number;
            results: components["schemas"]["LearningCourse"][];
        };
        LearningPathDetail: {
            /**
             * @description The language of the version shown (slice 018d: the other one when this is missing)
             *
             *     * `en` - English
             *     * `hi` - हिन्दी
             */
            content_locale: components["schemas"]["LanguageEnum"];
            course_count: number;
            cover: components["schemas"]["Image"] | null;
            description: string;
            /** Format: double */
            estimated_hours: number;
            fallback: boolean;
            items: components["schemas"]["PathStep"][];
            /**
             * Format: uuid
             * @description Stable across renames and language versions
             */
            key: string;
            level: components["schemas"]["CourseLevelEnum"];
            path: string;
            seo: components["schemas"]["CourseSeo"];
            slug: string;
            title: string;
            /** @description Sum of the public courses' durations */
            total_minutes: number;
            translations: components["schemas"]["TranslationLink"][];
        };
        LearningPathProgress: {
            courses: components["schemas"]["PathStepProgress"][];
            /** Format: uuid */
            key: string;
            /** @description The first unfinished course */
            next_course: components["schemas"]["ContinuePath"] | null;
            path: string;
            title: string;
        };
        LearningPathsPage: {
            count: number;
            next_page: number | null;
            page: number;
            results: components["schemas"]["LearningPathProgress"][];
        };
        LegalInfo: {
            /** Format: date */
            last_updated: string;
            version: string;
        };
        LessonBody: {
            /** @description Plain text (YouTube's description for synced lessons); URLs may be linked */
            about_video: string;
            allow_comments: boolean;
            /** @description Percent at which the lesson completes by itself (005 FR-007) */
            auto_complete_at: number | null;
            body: components["schemas"]["LessonBodyBlock"][];
            content_locale: components["schemas"]["LanguageEnum"];
            duration_minutes: number;
            fallback: boolean;
            /**
             * Format: uuid
             * @description Stable across renames and language versions
             */
            key: string;
            kind: components["schemas"]["LessonKindEnum"];
            /**
             * Format: date-time
             * @description First publication of the served page (VideoObject uploadDate)
             */
            published_at: string | null;
            /** @description Up to 3; empty when none is close enough (slice 010) */
            related_questions: components["schemas"]["LessonQuestion"][];
            resources: components["schemas"]["DocumentRef"][];
            slug: string;
            title: string;
            toc: components["schemas"]["TocEntry"][];
            /** @description Video lessons only (slice 004) */
            video: components["schemas"]["Playable"] | null;
        };
        LessonBodyBlock: {
            id: string;
            /** @enum {string} */
            type: "rich_text";
            value: components["schemas"]["RichTextBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "callout";
            value: components["schemas"]["CalloutBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "code";
            value: components["schemas"]["CodeBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "math";
            value: components["schemas"]["MathBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "table";
            value: components["schemas"]["TableBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "tabs";
            value: components["schemas"]["TabsBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "figure";
            value: components["schemas"]["FigureBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "video";
            value: components["schemas"]["VideoBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "quote";
            value: components["schemas"]["QuoteBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "downloads";
            value: components["schemas"]["DownloadsBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "faq";
            value: components["schemas"]["FaqBlock"];
        };
        LessonCourse: {
            /**
             * @description The language of the version shown (slice 018d: the other one when this is missing)
             *
             *     * `en` - English
             *     * `hi` - हिन्दी
             */
            content_locale: components["schemas"]["LanguageEnum"];
            fallback: boolean;
            format: components["schemas"]["CourseFormatEnum"];
            /**
             * Format: uuid
             * @description Stable across renames and language versions
             */
            key: string;
            path: string;
            slug: string;
            title: string;
        };
        LessonDetail: {
            chapter: components["schemas"]["ChapterRef"];
            course: components["schemas"]["LessonCourse"];
            curriculum: components["schemas"]["Chapter"][];
            lesson: components["schemas"]["LessonBody"];
            next: components["schemas"]["LessonRef"] | null;
            /** @description The Wagtail id of the page version shown (018b: Edit this page) */
            page_id: number;
            position: number;
            prev: components["schemas"]["LessonRef"] | null;
            seo: components["schemas"]["CourseSeo"];
            total: number;
            translations: components["schemas"]["TranslationLink"][];
        };
        /**
         * @description * `article` - Article
         *     * `resource` - Resource
         *     * `video` - Video
         * @enum {string}
         */
        LessonKindEnum: "article" | "resource" | "video";
        LessonPreview: {
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            kind: "lesson";
            lesson: components["schemas"]["LessonDetail"];
        };
        /**
         * @description * `lesson` - lesson
         * @enum {string}
         */
        LessonPreviewKindEnum: "lesson";
        /** @description A Question about the lesson's topic (slice 010, FR-021): a link, not a card. */
        LessonQuestion: {
            /**
             * @description The language of the version shown (slice 018d: the other one when this is missing)
             *
             *     * `en` - English
             *     * `hi` - हिन्दी
             */
            content_locale: components["schemas"]["LanguageEnum"];
            /** @description Subject name */
            context: string;
            fallback: boolean;
            /** Format: uuid */
            key: string;
            /** @description Locale-free path, e.g. /answers/what-is-x */
            path: string;
            title: string;
        };
        LessonRef: {
            /**
             * @description The language of the version shown (slice 018d: the other one when this is missing)
             *
             *     * `en` - English
             *     * `hi` - हिन्दी
             */
            content_locale: components["schemas"]["LanguageEnum"];
            duration_minutes: number;
            fallback: boolean;
            /**
             * Format: uuid
             * @description Stable across renames and language versions
             */
            key: string;
            kind: components["schemas"]["LessonKindEnum"];
            path: string;
            slug: string;
            title: string;
        };
        LessonState: {
            /** Format: date-time */
            completed_at: string | null;
            /** Format: date-time */
            last_touched_at: string;
            /** Format: uuid */
            lesson_key: string;
            percent: number;
            position: number;
        };
        /** @description For an admission letter, a "studies here" letter or one identity card (slice 026 US4). */
        LetterWriteRequest: {
            language?: components["schemas"]["LanguageEnum"];
            /** @default  */
            purpose: string;
            /**
             * Format: date
             * @description Admission: from (default: joined)
             */
            start?: string;
            /**
             * Format: date
             * @description Card (default: 31 March)
             */
            valid_until?: string;
        };
        LikeState: {
            like_count: number | null;
            liked: boolean;
        };
        Link: {
            external: boolean;
            href: string;
            label: string;
        };
        ListFilter: {
            author?: components["schemas"]["AuthorPublic"];
            description?: string;
            kind: components["schemas"]["ListFilterKindEnum"];
            name: string;
            seo: components["schemas"]["Seo"];
            slug: string;
        };
        /**
         * @description * `category` - category
         *     * `tag` - tag
         *     * `author` - author
         * @enum {string}
         */
        ListFilterKindEnum: "category" | "tag" | "author";
        Liveness: {
            status: components["schemas"]["LivenessStatusEnum"];
        };
        /**
         * @description * `ok` - ok
         * @enum {string}
         */
        LivenessStatusEnum: "ok";
        LogoStripBlock: {
            heading: string;
            logos: {
                alt: string;
                image: components["schemas"]["Image"];
                url: string;
            }[];
            options: components["schemas"]["CommonOptions"];
        };
        Made: {
            id: number;
            number: string;
        };
        Marker: {
            label: string;
            /** @description Seconds from the start */
            time: number;
        };
        Masterclass: {
            course: components["schemas"]["CourseDetail"];
            lesson: components["schemas"]["LessonBody"];
        };
        MasterclassPreview: {
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            kind: "masterclass";
            masterclass: components["schemas"]["Masterclass"];
        };
        /**
         * @description * `masterclass` - masterclass
         * @enum {string}
         */
        MasterclassPreviewKindEnum: "masterclass";
        MathBlock: {
            caption: string;
            latex: string;
            options: components["schemas"]["CommonOptions"];
        };
        Me: {
            readonly avatar_url: string | null;
            readonly bio: string;
            /** Format: date-time */
            readonly date_joined: string;
            readonly details_note_dismissed: boolean;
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
            readonly phone_prompt_later: boolean;
            readonly phone_verified: boolean;
            readonly preferred_language: components["schemas"]["LanguageEnum"];
            readonly roles: string[];
            readonly setu_available: boolean;
            readonly telegram_available: boolean;
        };
        MergeEntryRequest: {
            /** Format: date-time */
            completed_at: string | null;
            /** Format: uuid */
            lesson_key: string;
            percent: number;
            position: number;
            /** Format: date-time */
            touched_at: string;
        };
        MergeRequestRequest: {
            /** @description At most 500; bad entries are skipped */
            entries: components["schemas"]["MergeEntryRequest"][];
        };
        MergeResult: {
            merged: number;
            skipped: number;
        };
        MyBatch: {
            days: number[];
            /** Format: time */
            ends: string;
            name: string;
            room: string;
            /** Format: time */
            starts: string;
        };
        MyDocument: {
            /** Format: date */
            date: string;
            id: number;
            kind: components["schemas"]["DocumentKindEnum"];
            number: string;
        };
        MyMonth: {
            absent_days: string[];
            marked: number;
            /** @description YYYY-MM */
            month: string;
            present: number;
        };
        MyRegistration: {
            course_name: string;
            id: number;
            institute: string;
            name: string;
            /** @description The institute can't decide at the moment */
            paused: boolean;
            reason: string;
            /** Format: date-time */
            sent: string;
            slug: string;
            status: components["schemas"]["RegistrationStatusEnum"];
        };
        MyRegistrationForm: {
            /** @description A parent agreed before; it isn't asked again */
            agreed: boolean;
            answers: {
                [key: string]: unknown;
            };
            course: number;
            course_name: string;
            for_self: boolean;
            id: number;
            institute: string;
            name: string;
            /** @description The institute can't decide at the moment */
            paused: boolean;
            reason: string;
            /** Format: date-time */
            sent: string;
            slug: string;
            status: components["schemas"]["RegistrationStatusEnum"];
        };
        /** @description The student's page: for the student and the connected parents (FR-009). */
        MyStudent: {
            attendance: components["schemas"]["MyMonth"][];
            batch: components["schemas"]["MyBatch"] | null;
            course_name: string;
            documents: components["schemas"]["MyDocument"][];
            id: number;
            institute: string;
            name: string;
            number: string;
            /** @description Of the institute */
            phone: string;
            relation: components["schemas"]["StudentRelationEnum"];
            status: components["schemas"]["StudentStatusEnum"];
        };
        NamedRef: {
            name: string;
            slug: string;
        };
        NewInvite: {
            /** Format: date-time */
            expires_at: string;
            id: number;
            name: string;
            roles: components["schemas"]["InstituteRoleEnum"][];
            /**
             * Format: uri
             * @description Shown this one time
             */
            url: string;
        };
        NullEnum: null;
        OpenCourse: {
            about: string;
            id: number;
            name: string;
            subjects: string[];
        };
        /** @description What anybody reads before they register. No batches, seats or prices (V4, V5). */
        OpenInstitute: {
            agreement: components["schemas"]["Words"];
            city: string;
            courses: components["schemas"]["OpenCourse"][];
            name: string;
            /** @description Null until the owner published one */
            page: components["schemas"]["PublicPage"] | null;
            parts: components["schemas"]["FormPart"][];
        };
        Page: {
            content: components["schemas"]["PageContent"];
            /** @description An older or this version is public now */
            public: boolean;
            reason: string;
            /** @description `content` as a visitor would see it */
            shown: components["schemas"]["PublicPage"];
            state: components["schemas"]["PublicPageStateEnum"];
        };
        PageBodyBlock: {
            id: string;
            /** @enum {string} */
            type: "hero";
            value: components["schemas"]["HeroBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "rich_text";
            value: components["schemas"]["RichTextBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "heading";
            value: components["schemas"]["HeadingBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "feature_grid";
            value: components["schemas"]["FeatureGridBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "stats";
            value: components["schemas"]["StatsBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "testimonials";
            value: components["schemas"]["TestimonialsBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "timeline";
            value: components["schemas"]["TimelineBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "image_text";
            value: components["schemas"]["ImageTextBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "gallery";
            value: components["schemas"]["GalleryBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "video";
            value: components["schemas"]["VideoBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "quote";
            value: components["schemas"]["QuoteBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "callout";
            value: components["schemas"]["CalloutBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "faq";
            value: components["schemas"]["FaqBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "cta_banner";
            value: components["schemas"]["CtaBannerBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "announcement";
            value: components["schemas"]["AnnouncementBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "divider";
            value: components["schemas"]["DividerBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "continue_learning";
            value: components["schemas"]["ContinueLearningBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "columns";
            value: components["schemas"]["ColumnsBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "figure";
            value: components["schemas"]["FigureBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "code";
            value: components["schemas"]["CodeBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "math";
            value: components["schemas"]["MathBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "table";
            value: components["schemas"]["TableBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "tabs";
            value: components["schemas"]["TabsBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "downloads";
            value: components["schemas"]["DownloadsBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "course_carousel";
            value: components["schemas"]["CourseCarouselBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "path_showcase";
            value: components["schemas"]["PathShowcaseBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "qa_highlights";
            value: components["schemas"]["QaHighlightsBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "upi_donation";
            value: components["schemas"]["UpiDonationBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "goal_progress";
            value: components["schemas"]["GoalProgressBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "instructor_spotlight";
            value: components["schemas"]["InstructorSpotlightBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "logo_strip";
            value: components["schemas"]["LogoStripBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "supporters_wall";
            value: components["schemas"]["SupportersWallBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "contact_map";
            value: components["schemas"]["ContactMapBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "institute_gallery";
            value: components["schemas"]["InstituteGalleryBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "article_list";
            value: components["schemas"]["ArticleListBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "button_row";
            value: components["schemas"]["ButtonRowBlock"];
        } | {
            id: string;
            /** @enum {string} */
            type: "section";
            value: components["schemas"]["SectionBlock"];
        };
        /** @description What the institute writes. Plain text: no links, no prices, no way to pay (V4). */
        PageContent: {
            about: string;
            hours: string;
            logo: number | null;
            pictures: components["schemas"]["PagePictureRef"][];
            teachers: components["schemas"]["PageTeacher"][];
            /** @description Everybody named here agreed */
            teachers_agreed: boolean;
            whatsapp: string;
        };
        /** @description What the institute writes. Plain text: no links, no prices, no way to pay (V4). */
        PageContentRequest: {
            about: string;
            hours: string;
            logo: number | null;
            pictures: components["schemas"]["PagePictureRefRequest"][];
            teachers: components["schemas"]["PageTeacherRequest"][];
            /** @description Everybody named here agreed */
            teachers_agreed: boolean;
            whatsapp: string;
        };
        PageFile: {
            height: number;
            id: number;
            width: number;
        };
        PageFileFormRequest: {
            /** Format: binary */
            file: string;
            kind: components["schemas"]["PagePictureKindEnum"];
        };
        PagePath: {
            /** Format: date-time */
            last_published_at: string | null;
            locales: components["schemas"]["LanguageEnum"][];
            page_type: components["schemas"]["PageTypeEnum"];
            path: string;
        };
        PagePicture: {
            height: number;
            id: number;
            /** @description What the picture shows */
            text: string;
            width: number;
        };
        /**
         * @description * `logo` - Logo
         *     * `picture` - Picture
         * @enum {string}
         */
        PagePictureKindEnum: "logo" | "picture";
        PagePictureRef: {
            id: number;
            text: string;
        };
        PagePictureRefRequest: {
            id: number;
            text: string;
        };
        PagePreview: {
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            kind: "page";
            page: components["schemas"]["CmsPage"];
        };
        /**
         * @description * `page` - page
         * @enum {string}
         */
        PagePreviewKindEnum: "page";
        PageTeacher: {
            name: string;
            /** @default  */
            teaches: string;
        };
        PageTeacherRequest: {
            name: string;
            /** @default  */
            teaches: string;
        };
        /**
         * @description * `home` - home
         *     * `standard` - standard
         *     * `legal` - legal
         *     * `donate` - donate
         *     * `institute` - institute
         *     * `institute_gallery` - institute_gallery
         * @enum {string}
         */
        PageTypeEnum: "home" | "standard" | "legal" | "donate" | "institute" | "institute_gallery";
        /** @description The partner institute's contact (slice 016), apart from the site's own (`settings`). */
        PartnerInstitute: {
            address: string;
            /** @description The map link, else a Google Maps search for the address; null without both */
            directions_href: string | null;
            /** @description Null unless both times are set */
            hours: components["schemas"]["Hours"] | null;
            name: string;
            phone: string;
            /** @description tel: link; null without a phone */
            tel_href: string | null;
            /** @description wa.me link with the message in this language */
            whatsapp_href: string | null;
        };
        PatchedBatchWriteRequest: {
            closed?: boolean;
            course?: number;
            days?: number[];
            /** Format: time */
            ends?: string;
            name?: string;
            room?: string;
            seats?: number;
            /** Format: time */
            starts?: string;
            teacher?: number | null;
        };
        PatchedCommentEditRequest: {
            text?: string;
        };
        PatchedCourseRequest: {
            about?: string;
            in_form?: boolean;
            name?: string;
            subjects?: string[];
        };
        PatchedDetailsRequest: {
            address?: string;
            city?: string;
            phone?: string;
            teaches?: string;
        };
        PatchedMeUpdateRequest: {
            bio?: string;
            full_name?: string;
            phone?: string;
            preferred_language?: components["schemas"]["LanguageEnum"];
        };
        PatchedRolesRequest: {
            roles?: components["schemas"]["InstituteRoleEnum"][];
        };
        /** @description The answers, the seat, or whether the student left. */
        PatchedStudentWriteRequest: {
            /** @default false */
            agreed: boolean;
            answers?: {
                [key: string]: unknown;
            };
            left?: boolean;
            seat?: components["schemas"]["SeatRequest"];
        };
        PatchedSuggestionUpdateRequest: {
            credit_consent?: boolean;
        };
        PatchedTelegramUpdateRequest: {
            updates?: boolean;
        };
        PathCard: {
            /**
             * @description The language of the version shown (slice 018d: the other one when this is missing)
             *
             *     * `en` - English
             *     * `hi` - हिन्दी
             */
            content_locale: components["schemas"]["LanguageEnum"];
            course_count: number;
            cover: components["schemas"]["Image"] | null;
            description: string;
            /** Format: double */
            estimated_hours: number;
            fallback: boolean;
            /**
             * Format: uuid
             * @description Stable across renames and language versions
             */
            key: string;
            level: components["schemas"]["CourseLevelEnum"];
            path: string;
            slug: string;
            title: string;
            /** @description Sum of the public courses' durations */
            total_minutes: number;
        };
        PathShowcaseBlock: {
            heading: string;
            options: components["schemas"]["CommonOptions"];
            paths: (components["schemas"]["PathCard"] & {
                courses: components["schemas"]["CourseCard"][];
            })[];
            /** @enum {string} */
            variant: "stepper" | "cards";
        };
        PathStep: {
            course: components["schemas"]["CourseCard"];
            note: string;
        };
        PathStepProgress: {
            /** Format: uuid */
            course_key: string;
            progress: components["schemas"]["CourseProgressSummary"];
        };
        /**
         * @description * `cash` - Cash
         *     * `upi` - UPI
         *     * `cheque` - Cheque
         *     * `bank` - Bank transfer
         *     * `other` - Other
         * @enum {string}
         */
        PaymentWayEnum: "cash" | "upi" | "cheque" | "bank" | "other";
        Person: {
            /** @description For heads only */
            email: string | null;
            id: number;
            me: boolean;
            name: string;
            roles: components["schemas"]["InstituteRoleEnum"][];
            /** Format: date-time */
            since: string;
        };
        /** @description One institute in "my institutes": a place in it, or an application of one's own. */
        Place: {
            city: string;
            name: string;
            reason: string;
            roles: components["schemas"]["InstituteRoleEnum"][];
            slug: string;
            status: components["schemas"]["InstituteStatusEnum"];
        };
        Playable: {
            /** Format: double */
            aspect_ratio: number;
            captions: components["schemas"]["CaptionTrack"][];
            /** Format: double */
            duration_seconds: number | null;
            /** @description Locale-free path of the embed page (VideoObject embedUrl, slice 008) */
            embed_url: string;
            has_audio: boolean;
            hls_url: string | null;
            markers: components["schemas"]["Marker"][];
            poster: components["schemas"]["Image"] | null;
            provider: components["schemas"]["PlayableProviderEnum"];
            thumbnails_url: string | null;
            title: string;
            transcript: components["schemas"]["Transcript"] | null;
            youtube_id: string | null;
        };
        /**
         * @description * `self` - self
         *     * `youtube` - youtube
         * @enum {string}
         */
        PlayableProviderEnum: "self" | "youtube";
        PreviewPayload: components["schemas"]["PagePreview"] | components["schemas"]["CoursesIndexPreview"] | components["schemas"]["CoursePreview"] | components["schemas"]["MasterclassPreview"] | components["schemas"]["LessonPreview"] | components["schemas"]["AnswersIndexPreview"] | components["schemas"]["QuestionPreview"] | components["schemas"]["ArticlePreview"];
        Profile: {
            answers: {
                [key: string]: unknown;
            };
            questions: components["schemas"]["ProfileQuestion"][];
        };
        ProfileChoice: {
            key: string;
            label: string;
        };
        ProfileQuestion: {
            choices: components["schemas"]["ProfileChoice"][];
            hint: string;
            key: string;
            kind: components["schemas"]["ProfileQuestionKindEnum"];
            label: string;
            max_length: number | null;
            shown_if: components["schemas"]["ShownIf"] | null;
        };
        /**
         * @description * `text` - Short text
         *     * `choice` - One choice
         *     * `multi` - Several choices
         *     * `subjects` - Subjects (several, from the site's Subjects)
         * @enum {string}
         */
        ProfileQuestionKindEnum: "text" | "choice" | "multi" | "subjects";
        ProfileUpdateRequest: {
            answers: {
                [key: string]: unknown | null;
            };
        };
        /**
         * @description * `phone_later` - phone_later
         *     * `details_note` - details_note
         * @enum {string}
         */
        PromptEnum: "phone_later" | "details_note";
        /**
         * @description A member's answer to one of the gentle prompts (slice 019): "Later" on the phone card, or the
         *     "Add more about you" note dismissed. The first time is kept.
         */
        PromptRequest: {
            prompt: components["schemas"]["PromptEnum"];
        };
        /** @description The page as a visitor sees it. */
        PublicPage: {
            about: string;
            address: string;
            hours: string;
            logo: components["schemas"]["PageFile"] | null;
            phone: string;
            pictures: components["schemas"]["PagePicture"][];
            teachers: components["schemas"]["PageTeacher"][];
            whatsapp: string;
        };
        /**
         * @description * `draft` - Not sent
         *     * `waiting` - Waiting for the check
         *     * `live` - Public
         *     * `returned` - Sent back
         * @enum {string}
         */
        PublicPageStateEnum: "draft" | "waiting" | "live" | "returned";
        /**
         * @description * `account` - Account (terms & privacy)
         *     * `telegram_updates` - Updates on Telegram
         * @enum {string}
         */
        PurposeEnum: "account" | "telegram_updates";
        QaError: {
            code: string;
            detail: string;
        };
        QaFacetOption: {
            count: number;
            label: string;
            /** @description Slug */
            value: string;
        };
        QaFacets: {
            subjects: components["schemas"]["QaFacetOption"][];
            tags: components["schemas"]["QaFacetOption"][];
        };
        QaHighlightsBlock: {
            cards: components["schemas"]["QuestionCard"][];
            heading: string;
            limit: number;
            options: components["schemas"]["CommonOptions"];
            /** @description Slugs */
            questions: string[];
            see_all: boolean;
            see_all_href: string | null;
            /** @enum {string} */
            source: "latest" | "manual";
        };
        Question: {
            choices?: string[];
            en: string;
            hi?: string;
            key?: string;
            kind: components["schemas"]["FormQuestionKindEnum"];
        };
        QuestionCard: {
            /**
             * @description The language of the version shown (slice 018d: the other one when this is missing)
             *
             *     * `en` - English
             *     * `hi` - हिन्दी
             */
            content_locale: components["schemas"]["LanguageEnum"];
            /** Format: double */
            duration_seconds: number | null;
            fallback: boolean;
            /**
             * Format: uuid
             * @description Stable across renames and language versions
             */
            key: string;
            /** @description Null below the site's threshold (006 FR-002) */
            like_count: number | null;
            /** @description Locale-free path, e.g. /answers/what-is-a-fraction */
            path: string;
            /** Format: date-time */
            published_at: string;
            slug: string;
            subject: components["schemas"]["SubjectRef"];
            tags: components["schemas"]["TagRef"][];
            /** @description The video's poster */
            thumbnail: components["schemas"]["Image"] | null;
            title: string;
        };
        QuestionDetail: {
            allow_comments: boolean;
            /** @description Written answer (lesson block set); may be empty */
            answer: components["schemas"]["LessonBodyBlock"][];
            /** @description 'Priya S.', only with the learner's consent (007 R8) */
            asked_by: string | null;
            /**
             * @description The language of the version shown (slice 018d: the other one when this is missing)
             *
             *     * `en` - English
             *     * `hi` - हिन्दी
             */
            content_locale: components["schemas"]["LanguageEnum"];
            /** Format: double */
            duration_seconds: number | null;
            fallback: boolean;
            /**
             * Format: uuid
             * @description Stable across renames and language versions
             */
            key: string;
            /** @description Null below the site's threshold (006 FR-002) */
            like_count: number | null;
            /** @description The Wagtail id of the page version shown (018b: Edit this page) */
            page_id: number;
            /** @description Locale-free path, e.g. /answers/what-is-a-fraction */
            path: string;
            /** Format: date-time */
            published_at: string;
            question: string;
            related: components["schemas"]["QuestionCard"][];
            related_content: components["schemas"]["RelatedContent"] | null;
            seo: components["schemas"]["CourseSeo"];
            slug: string;
            subject: components["schemas"]["SubjectRef"];
            tags: components["schemas"]["TagRef"][];
            /** @description The video's poster */
            thumbnail: components["schemas"]["Image"] | null;
            title: string;
            translations: components["schemas"]["TranslationLink"][];
            video: components["schemas"]["Playable"];
        };
        QuestionList: {
            count: number;
            facets: components["schemas"]["QaFacets"];
            next_page: number | null;
            /** @description The Answers section page (018b) */
            page_id: number | null;
            results: components["schemas"]["QuestionCard"][];
        };
        QuestionPreview: {
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            kind: "question";
            question: components["schemas"]["QuestionDetail"];
        };
        /**
         * @description * `question` - question
         * @enum {string}
         */
        QuestionPreviewKindEnum: "question";
        QuestionRequest: {
            choices?: string[];
            en: string;
            hi?: string;
            key?: string;
            kind: components["schemas"]["FormQuestionKindEnum"];
        };
        QuoteBlock: {
            author: string;
            avatar: components["schemas"]["Image"] | null;
            options: components["schemas"]["CommonOptions"];
            role: string;
            /** @enum {string} */
            style: "quote" | "pull";
            text: string;
        };
        ReasonRequest: {
            reason: string;
        };
        ReceiptWriteRequest: {
            /** Format: date */
            date?: string;
            language: components["schemas"]["LanguageEnum"];
            purpose: string;
            received_from: string;
            /** @default  */
            reference: string;
            rupees: number;
            student?: number | null;
            way: components["schemas"]["PaymentWayEnum"];
        };
        Record: {
            action: components["schemas"]["InstituteRecordEnum"];
            /** @description Null: a former person */
            actor: string | null;
            /** Format: date-time */
            at: string;
            detail: {
                [key: string]: unknown;
            };
            subject: string | null;
        };
        Redirect: {
            permanent: boolean;
            /** @description Locale-free current path */
            to: string;
        };
        Registration: {
            age: number | null;
            /** Format: date-time */
            agreed_at: string | null;
            agreed_name: string;
            answers: {
                [key: string]: unknown;
            };
            course: number;
            course_name: string;
            for_self: boolean;
            /** @description Nobody opened it for two days */
            forgotten: boolean;
            id: number;
            name: string;
            reason: string;
            /** @description Numbers of students who look the same */
            same_child: string[];
            sender: string | null;
            /** Format: date-time */
            sent: string;
            status: components["schemas"]["RegistrationStatusEnum"];
            student: number | null;
        };
        RegistrationRow: {
            course_name: string;
            /** @description Nobody opened it for two days */
            forgotten: boolean;
            id: number;
            name: string;
            /** Format: date-time */
            sent: string;
            status: components["schemas"]["RegistrationStatusEnum"];
            student: number | null;
        };
        Registrations: {
            counts: {
                [key: string]: number;
            };
            rows: components["schemas"]["RegistrationRow"][];
        };
        /**
         * @description * `new` - New
         *     * `contact` - In contact
         *     * `waiting` - Waiting list
         *     * `accepted` - Accepted
         *     * `declined` - Declined
         * @enum {string}
         */
        RegistrationStatusEnum: "new" | "contact" | "waiting" | "accepted" | "declined";
        RelatedContent: {
            course: components["schemas"]["CourseCard"];
            kind: components["schemas"]["SavedItemTypeEnum"];
            lesson: components["schemas"]["LessonRef"] | null;
        };
        ReplyPage: {
            next: string | null;
            results: components["schemas"]["Comment"][];
        };
        Reported: {
            reported: boolean;
        };
        /**
         * @description * `spam` - Spam
         *     * `abuse` - Abuse or harassment
         *     * `inappropriate` - Inappropriate for learners
         *     * `other` - Something else
         * @enum {string}
         */
        ReportReasonEnum: "spam" | "abuse" | "inappropriate" | "other";
        ReportRequest: {
            percent: number;
            /** @description Video: seconds. Article: reading depth 0-100 */
            position: number;
        };
        ResumeLesson: {
            /** Format: uuid */
            key: string;
            path: string;
            title: string;
        };
        RichTextBlock: {
            /** @description Sanitised HTML */
            body: string;
            options: components["schemas"]["CommonOptions"];
        };
        /** @description A saved block from the admin's preview (slice 018a, contracts/api.md). */
        SavedBlockPreview: {
            /** @description The previewed block, as a one-item stream */
            body: components["schemas"]["PageBodyBlock"][];
            language: components["schemas"]["LanguageEnum"];
            name: string;
        };
        SavedItem: {
            course: components["schemas"]["CourseCard"];
            /** Format: uuid */
            key: string;
            lesson: components["schemas"]["SavedLesson"] | null;
            /** Format: date-time */
            saved_at: string;
            type: components["schemas"]["SavedItemTypeEnum"];
        };
        SavedItemsPage: {
            count: number;
            next_page: number | null;
            page: number;
            results: components["schemas"]["SavedItem"][];
        };
        /**
         * @description * `course` - course
         *     * `lesson` - lesson
         * @enum {string}
         */
        SavedItemTypeEnum: "course" | "lesson";
        SavedLesson: {
            /** Format: uuid */
            key: string;
            path: string;
            title: string;
        };
        SavedState: {
            saved: boolean;
        };
        SearchError: {
            code: components["schemas"]["SearchErrorCodeEnum"];
        };
        /**
         * @description * `query_too_short` - query_too_short
         * @enum {string}
         */
        SearchErrorCodeEnum: "query_too_short";
        SearchGroup: {
            kind: components["schemas"]["ContentKindEnum"];
            results: components["schemas"]["SearchResult"][];
            /** @description Matches found (at most 50) */
            total: number;
        };
        SearchPage: {
            count: number;
            kind: components["schemas"]["ContentKindEnum"];
            /** @description Next page number */
            next: number | null;
            query: string;
            results: components["schemas"]["SearchResult"][];
            semantic: boolean;
        };
        SearchPreview: {
            groups: components["schemas"]["SearchGroup"][];
            query: string;
            /** @description False: meaning matching was skipped (FR-004) */
            semantic: boolean;
        };
        SearchResult: {
            /**
             * @description The language the title is shown in (slice 018d)
             *
             *     * `en` - English
             *     * `hi` - हिन्दी
             */
            content_locale: components["schemas"]["LanguageEnum"];
            /** @description Lesson: course title; Question/course: subject; path: summary */
            context: string;
            /** @description Shown in its original language: not written in the reader's */
            fallback: boolean;
            /**
             * Format: uuid
             * @description Stable across renames and language versions
             */
            key: string;
            kind: components["schemas"]["ContentKindEnum"];
            /** @description Courses; paths: courses */
            lesson_count: number | null;
            minutes: number | null;
            /** @description Locale-free path, e.g. /courses/algebra/intro */
            path: string;
            thumbnail: components["schemas"]["Image"] | null;
            title: string;
        };
        SeatRequest: {
            batch?: number | null;
            course: number;
            /**
             * @description Into a full batch, on purpose
             * @default false
             */
            full_ok: boolean;
        };
        SectionBlock: {
            /** @enum {string} */
            align: "start" | "center" | "end";
            background: components["schemas"]["Image"] | null;
            columns: components["schemas"]["SectionColumn"][];
            heading: components["schemas"]["SectionHeading"] | null;
            /** @enum {string} */
            layout: "1" | "1-1" | "2-1" | "1-2" | "1-1-1" | "1-1-1-1";
            options: components["schemas"]["CommonOptions"];
        };
        SectionColumn: {
            blocks: ({
                id: string;
                /** @enum {string} */
                type: "rich_text";
                value: components["schemas"]["RichTextBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "heading";
                value: components["schemas"]["HeadingBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "feature_grid";
                value: components["schemas"]["FeatureGridBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "stats";
                value: components["schemas"]["StatsBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "testimonials";
                value: components["schemas"]["TestimonialsBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "timeline";
                value: components["schemas"]["TimelineBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "image_text";
                value: components["schemas"]["ImageTextBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "gallery";
                value: components["schemas"]["GalleryBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "video";
                value: components["schemas"]["VideoBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "quote";
                value: components["schemas"]["QuoteBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "callout";
                value: components["schemas"]["CalloutBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "faq";
                value: components["schemas"]["FaqBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "cta_banner";
                value: components["schemas"]["CtaBannerBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "divider";
                value: components["schemas"]["DividerBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "figure";
                value: components["schemas"]["FigureBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "code";
                value: components["schemas"]["CodeBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "math";
                value: components["schemas"]["MathBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "table";
                value: components["schemas"]["TableBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "tabs";
                value: components["schemas"]["TabsBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "downloads";
                value: components["schemas"]["DownloadsBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "course_carousel";
                value: components["schemas"]["CourseCarouselBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "path_showcase";
                value: components["schemas"]["PathShowcaseBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "qa_highlights";
                value: components["schemas"]["QaHighlightsBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "upi_donation";
                value: components["schemas"]["UpiDonationBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "goal_progress";
                value: components["schemas"]["GoalProgressBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "instructor_spotlight";
                value: components["schemas"]["InstructorSpotlightBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "logo_strip";
                value: components["schemas"]["LogoStripBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "supporters_wall";
                value: components["schemas"]["SupportersWallBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "contact_map";
                value: components["schemas"]["ContactMapBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "institute_gallery";
                value: components["schemas"]["InstituteGalleryBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "article_list";
                value: components["schemas"]["ArticleListBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "button_row";
                value: components["schemas"]["ButtonRowBlock"];
            })[];
        };
        SectionHeading: {
            /** @enum {string} */
            align: "start" | "center";
            eyebrow: string;
            subtitle: string;
            title: string;
        };
        /** @description A filled-in form: from the website, or at the counter. */
        SendRequest: {
            /** @default false */
            agreed: boolean;
            answers: {
                [key: string]: unknown;
            };
            course: number;
            for_self: boolean;
            /** @default hi */
            language: components["schemas"]["LanguageEnum"];
        };
        Sent: {
            id: number;
        };
        Seo: {
            description: string;
            image: components["schemas"]["Image"] | null;
            noindex: boolean;
            title: string;
        };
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
        Session: {
            user: components["schemas"]["SessionUser"] | null;
        };
        SessionUser: {
            ask_phone: boolean;
            avatar_url: string | null;
            can_admin: boolean;
            /** Format: email */
            email: string;
            full_name: string;
        };
        Setu: {
            institutes: components["schemas"]["Place"][];
            may_apply: boolean;
            telegram: boolean;
        };
        /**
         * @description * `whatsapp` - WhatsApp
         *     * `facebook` - Facebook
         *     * `copy` - Copy link
         *     * `native` - Device share sheet
         * @enum {string}
         */
        ShareChannelEnum: "whatsapp" | "facebook" | "copy" | "native";
        /**
         * @description * `en` - English
         *     * `hi` - Hindi
         * @enum {string}
         */
        ShareEventCreateLanguageEnum: "en" | "hi";
        /** @description One share (slice 008 US4): what was shared, how, in which language. No personal data. */
        ShareEventCreateRequest: {
            channel: components["schemas"]["ShareChannelEnum"];
            /**
             * Format: uuid
             * @description The content's `key` (translation_key)
             */
            key: string;
            kind: components["schemas"]["ContentKindEnum"];
            language: components["schemas"]["ShareEventCreateLanguageEnum"];
        };
        ShownIf: {
            choice: string;
            question: string;
        };
        SimilarQuestions: {
            results: components["schemas"]["QuestionCard"][];
        };
        /** @description A draft question (slice 010 US4). Never stored, logged or cached (FR-018). */
        SimilarRequestRequest: {
            /** @default en */
            locale: components["schemas"]["LanguageEnum"];
            /** @description Title and details as typed; 3+ words */
            text: string;
        };
        /** @description Preview images (1200x630 cards) for home and the listing routes (slice 008). */
        SiteCards: {
            answers: components["schemas"]["Image"];
            courses: components["schemas"]["Image"];
            home: components["schemas"]["Image"];
            paths: components["schemas"]["Image"];
        };
        SiteChrome: {
            announcement: components["schemas"]["Announcement"] | null;
            cards: components["schemas"]["SiteCards"];
            footer: components["schemas"]["Footer"] | null;
            /** @description Null when no partner institute is recorded */
            institute: components["schemas"]["PartnerInstitute"] | null;
            navigation: components["schemas"]["Link"][];
            sections: components["schemas"]["SiteSections"];
            settings: components["schemas"]["SiteSettings"];
        };
        SiteInfo: {
            id: string;
            name: string;
            url: string;
        };
        SitemapEntry: {
            /** Format: date-time */
            lastmod: string | null;
            locales: components["schemas"]["SitemapEntryLocalesEnum"][];
            /** @description Locale-less path, e.g. /courses/algebra-basics */
            path: string;
        };
        /**
         * @description * `en` - en
         *     * `hi` - hi
         * @enum {string}
         */
        SitemapEntryLocalesEnum: "en" | "hi";
        SitemapIndex: {
            sections: components["schemas"]["SitemapSection"][];
        };
        SitemapSection: {
            /** Format: date-time */
            lastmod: string | null;
            name: components["schemas"]["SitemapSectionNameEnum"];
            /** @description Number of files: /sitemaps/{name}-{n}.xml past 1 */
            pages: number;
        };
        SitemapSectionEntries: {
            entries: components["schemas"]["SitemapEntry"][];
        };
        /**
         * @description * `pages` - pages
         *     * `courses` - courses
         *     * `lessons` - lessons
         *     * `paths` - paths
         *     * `subjects` - subjects
         *     * `questions` - questions
         *     * `blog` - blog
         * @enum {string}
         */
        SitemapSectionNameEnum: "pages" | "courses" | "lessons" | "paths" | "subjects" | "questions" | "blog";
        /** @description True when the section has something public (slice 026b): the menus leave empty ones out. */
        SiteSections: {
            answers: boolean;
            blog: boolean;
            courses: boolean;
            paths: boolean;
        };
        SiteSettings: {
            address: string;
            contact_email: string;
            phone: string;
            social: components["schemas"]["SocialLinks"];
            /** @description Null when no UPI ID is set (slice 009) */
            upi: components["schemas"]["UpiPayload"] | null;
            upi_vpa: string;
            whatsapp: string;
        };
        Slip: {
            institute: string;
            /** @description The student's first name only */
            name: string;
        };
        SocialLinks: {
            facebook: string;
            instagram: string;
            youtube: string;
        };
        /**
         * @description * `relevance` - relevance
         *     * `recommended` - recommended
         *     * `newest` - newest
         *     * `shortest` - shortest
         *     * `most_watched` - most_watched
         * @enum {string}
         */
        SortEnum: "relevance" | "recommended" | "newest" | "shortest" | "most_watched";
        /**
         * @description * `email_signup` - Email sign-up
         *     * `google` - Google
         *     * `facebook` - Facebook
         *     * `dummy` - Dummy (tests)
         *     * `telegram` - Telegram bot
         *     * `website` - Website
         * @enum {string}
         */
        SourceEnum: "email_signup" | "google" | "facebook" | "dummy" | "telegram" | "website";
        StatItem: {
            label: string;
            prefix: string;
            suffix: string;
            value: number;
        };
        StatsBlock: {
            heading: string;
            items: components["schemas"]["StatItem"][];
            options: components["schemas"]["CommonOptions"];
        };
        StepCheckRequest: {
            code: string;
        };
        Student: {
            accounts: components["schemas"]["Access"][];
            age: number;
            /** Format: date-time */
            agreed_at: string | null;
            agreed_name: string;
            answers: {
                [key: string]: unknown;
            };
            batch: number | null;
            batch_name: string | null;
            course: number;
            course_name: string;
            id: number;
            name: string;
            number: string;
            papers: components["schemas"]["StudentPaper"][];
            phone: string;
            /** Format: date-time */
            since: string;
            status: components["schemas"]["StudentStatusEnum"];
        };
        StudentLog: {
            action: components["schemas"]["StudentLogEnum"];
            /** Format: date-time */
            at: string;
            /** @description Null: a former person */
            by: string | null;
            detail: {
                [key: string]: unknown;
            };
        };
        /**
         * @description * `added` - Added
         *     * `opened` - Looked at
         *     * `changed` - Changed
         *     * `batch` - Batch changed
         *     * `paper_added` - Paper added
         *     * `paper_removed` - Paper removed
         *     * `slip` - Joining slip made
         *     * `left` - Left the institute
         *     * `back` - Came back
         *     * `connected` - Account connected
         *     * `disconnected` - Account removed
         *     * `document` - Document made
         * @enum {string}
         */
        StudentLogEnum: "added" | "opened" | "changed" | "batch" | "paper_added" | "paper_removed" | "slip" | "left" | "back" | "connected" | "disconnected" | "document";
        StudentPaper: {
            id: number;
            kind: components["schemas"]["StudentPaperKindEnum"];
            name: string;
            type: string;
        };
        /** @description Multipart: JPG, PNG or WebP up to 5 MB; a paper may be a PDF up to 2 MB. */
        StudentPaperFormRequest: {
            /** Format: binary */
            file: string;
            kind: components["schemas"]["StudentPaperKindEnum"];
            /** @default  */
            name: string;
        };
        /**
         * @description * `photo` - Photo of the student
         *     * `paper` - Paper
         * @enum {string}
         */
        StudentPaperKindEnum: "photo" | "paper";
        /**
         * @description * `self` - The student
         *     * `parent` - A parent
         * @enum {string}
         */
        StudentRelationEnum: "self" | "parent";
        StudentRow: {
            batch_name: string | null;
            course_name: string;
            id: number;
            name: string;
            number: string;
            phone: string;
            status: components["schemas"]["StudentStatusEnum"];
        };
        Students: {
            pages: number;
            rows: components["schemas"]["StudentRow"][];
            total: number;
        };
        /**
         * @description * `active` - Active
         *     * `left` - Left
         * @enum {string}
         */
        StudentStatusEnum: "active" | "left";
        StudentWork: {
            caption: string;
            image: components["schemas"]["Image"] | null;
            program: string | null;
            program_label: string | null;
        };
        Subject: {
            colour: string;
            /**
             * @description The language of the version shown (slice 018d: the other one when this is missing)
             *
             *     * `en` - English
             *     * `hi` - हिन्दी
             */
            content_locale: components["schemas"]["LanguageEnum"];
            course_count: number;
            fallback: boolean;
            icon: string;
            name: string;
            short_description: string;
            slug: string;
        };
        SubjectChoice: {
            label: string;
            /** @description Subject slug */
            value: string;
        };
        SubjectDetail: {
            colour: string;
            /**
             * @description The language of the version shown (slice 018d: the other one when this is missing)
             *
             *     * `en` - English
             *     * `hi` - हिन्दी
             */
            content_locale: components["schemas"]["LanguageEnum"];
            course_count: number;
            fallback: boolean;
            icon: string;
            intro: components["schemas"]["PageBodyBlock"][];
            name: string;
            seo: components["schemas"]["CourseSeo"];
            short_description: string;
            slug: string;
            translations: components["schemas"]["TranslationLink"][];
        };
        SubjectRef: {
            colour: string;
            icon: string;
            name: string;
            slug: string;
        };
        SubjectRow: {
            courses: components["schemas"]["CourseCard"][];
            subject: components["schemas"]["SubjectRef"];
            total: number;
        };
        Suggestion: {
            /** Format: date-time */
            created_at: string;
            credit_consent: boolean;
            decline_reason: components["schemas"]["DeclineReasonEnum"] | components["schemas"]["NullEnum"];
            details: string;
            id: number;
            /** @description The answer, or an existing answer named when declining */
            question: components["schemas"]["SuggestionQuestion"] | null;
            staff_note: string | null;
            status: components["schemas"]["SuggestionStatusEnum"];
            subject: components["schemas"]["SubjectRef"] | null;
            title: string;
            /** Format: date-time */
            updated_at: string;
        };
        SuggestionCreateRequest: {
            /** @default false */
            credit_consent: boolean;
            details?: string;
            /** @description Subject slug */
            subject?: string;
            title: string;
        };
        SuggestionPage: {
            /** @description Cursor for the next page */
            next: string | null;
            results: components["schemas"]["Suggestion"][];
            /** @description Choices for the form's subject */
            subjects: components["schemas"]["SubjectChoice"][];
            /** @description How a credit would show the viewer, e.g. 'Priya S.' */
            your_name: string | null;
        };
        SuggestionQuestion: {
            path: string;
            slug: string;
            title: string;
        };
        /**
         * @description * `new` - New
         *     * `accepted` - Accepted
         *     * `answered` - Answered
         *     * `declined` - Declined
         *     * `withdrawn` - Withdrawn
         * @enum {string}
         */
        SuggestionStatusEnum: "new" | "accepted" | "answered" | "declined" | "withdrawn";
        SupportersWallBlock: {
            /** @enum {string} */
            card_style: "elevated" | "outlined" | "plain";
            entries: {
                message: string;
                /** @description YYYY-MM (when it was approved, IST) */
                month: string;
                name: string;
            }[];
            heading: string;
            limit: number;
            options: components["schemas"]["CommonOptions"];
        };
        Tab: {
            blocks: ({
                id: string;
                /** @enum {string} */
                type: "rich_text";
                value: components["schemas"]["RichTextBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "callout";
                value: components["schemas"]["CalloutBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "code";
                value: components["schemas"]["CodeBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "math";
                value: components["schemas"]["MathBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "table";
                value: components["schemas"]["TableBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "figure";
                value: components["schemas"]["FigureBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "quote";
                value: components["schemas"]["QuoteBlock"];
            } | {
                id: string;
                /** @enum {string} */
                type: "downloads";
                value: components["schemas"]["DownloadsBlock"];
            })[];
            title: string;
        };
        TableBlock: {
            caption: string;
            first_col_header: boolean;
            header_row: boolean;
            options: components["schemas"]["CommonOptions"];
            rows: string[][];
            striped: boolean;
        };
        TabsBlock: {
            options: components["schemas"]["CommonOptions"];
            tabs: components["schemas"]["Tab"][];
        };
        TagRef: {
            name: string;
            slug: string;
        };
        Teacher: {
            id: number;
            name: string;
        };
        TelegramCode: {
            /** Format: date-time */
            expires_at: string;
            /** Format: uri */
            url: string;
        };
        TelegramCodeRequestRequest: {
            consent: boolean;
        };
        TelegramGroup: {
            joining: components["schemas"]["JoiningEnum"];
            kind: components["schemas"]["TelegramGroupKindEnum"];
            state: components["schemas"]["TelegramGroupStateEnum"];
            title: string;
            /** Format: uri */
            url: string;
        };
        /**
         * @description * `group` - group
         *     * `channel` - channel
         * @enum {string}
         */
        TelegramGroupKindEnum: "group" | "channel";
        /**
         * @description * `none` - none
         *     * `waiting` - waiting
         *     * `in` - in
         * @enum {string}
         */
        TelegramGroupStateEnum: "none" | "waiting" | "in";
        /**
         * @description * `verified` - verified
         *     * `not_shared` - not_shared
         *     * `mismatch` - mismatch
         * @enum {string}
         */
        TelegramPhoneEnum: "verified" | "not_shared" | "mismatch";
        TelegramState: {
            blocked: boolean | null;
            connected: boolean;
            /** Format: date-time */
            linked_at: string | null;
            name: string | null;
            phone: components["schemas"]["TelegramPhoneEnum"] | components["schemas"]["NullEnum"];
            updates: boolean | null;
            username: string | null;
        };
        TestimonialsBlock: {
            /** @enum {string} */
            card_style: "elevated" | "outlined" | "plain";
            count: number;
            heading: string;
            items: {
                name: string;
                photo: {
                    /** @description Empty for decorative images */
                    alt: string;
                    height: number;
                    sources: {
                        srcset: string;
                        type: string;
                    }[];
                    src: string;
                    width: number;
                } | null;
                quote: string;
                role: string;
            }[];
            options: components["schemas"]["CommonOptions"];
            /** @enum {string} */
            source: "latest" | "manual";
            /** @enum {string} */
            variant: "carousel" | "masonry" | "single";
        };
        TimelineBlock: {
            heading: string;
            items: components["schemas"]["TimelineItem"][];
            options: components["schemas"]["CommonOptions"];
            /** @enum {string} */
            variant: "vertical" | "horizontal";
        };
        TimelineItem: {
            body: string;
            date_label: string;
            /** @enum {string} */
            status: "done" | "in_progress" | "planned";
            title: string;
        };
        TocEntry: {
            id: string;
            level: number;
            text: string;
        };
        Today: {
            /** Format: date */
            date: string;
            rows: components["schemas"]["TodayRow"][];
        };
        TodayBatch: {
            course_name: string;
            /** Format: time */
            ends: string;
            id: number;
            name: string;
            room: string;
            /** Format: time */
            starts: string;
        };
        TodayRow: {
            absent: number;
            batch: components["schemas"]["TodayBatch"];
            marked: boolean;
            students: number;
        };
        Trailer: {
            /** Format: double */
            aspect_ratio: number;
            captions: components["schemas"]["CaptionTrack"][];
            /** Format: double */
            duration_seconds: number | null;
            /** @description Locale-free path of the embed page (slice 004) */
            embed_url: string;
            has_audio: boolean;
            hls_url: string | null;
            markers: components["schemas"]["Marker"][];
            poster: components["schemas"]["Image"] | null;
            provider: components["schemas"]["PlayableProviderEnum"];
            thumbnails_url: string | null;
            title: string;
            transcript: components["schemas"]["Transcript"] | null;
            youtube_id: string | null;
        };
        Transcript: {
            cues: components["schemas"]["Cue"][];
            /** @description True when shown in another language */
            fallback: boolean;
            kind: components["schemas"]["TranscriptKindEnum"];
            language: string;
            text: string | null;
        };
        /**
         * @description * `timed` - Timed
         *     * `plain` - Plain
         * @enum {string}
         */
        TranscriptKindEnum: "timed" | "plain";
        TranslationLink: {
            locale: components["schemas"]["LanguageEnum"];
            path: string;
        };
        UpiApp: {
            id: components["schemas"]["IdEnum"];
            link: string;
        };
        UpiDonationBlock: {
            /** @description Suggested amounts; `link` only when the Admin allows prefilled amounts */
            amounts: {
                link: string | null;
                rupees: number;
            }[];
            appeal: string;
            donate_href: string;
            heading: string;
            options: components["schemas"]["CommonOptions"];
            tell_us_href: string;
            upi: components["schemas"]["UpiPayload"] | null;
            /** @enum {string} */
            variant: "full" | "compact";
        };
        /** @description How to pay by UPI, built by `donations.upi` (the web never builds a UPI link). */
        UpiPayload: {
            /** @description iOS: one link per app, then `other` */
            apps: components["schemas"]["UpiApp"][];
            /** @description upi://pay?… without an amount */
            link: string;
            payee_name: string;
            prefill_amounts: boolean;
            /** @description What the QR encodes; never carries an amount */
            qr_text: string;
            vpa: string;
        };
        UploadTicket: {
            chunk_size: number;
            endpoint: string;
            /** Format: date-time */
            expires_at: string;
            max_size: number;
            ticket: string;
        };
        UploadTicketRequestRequest: {
            filename: string;
            size: number;
            /** @default  */
            type: string;
        };
        VideoBlock: {
            aspect_ratio: number;
            caption: string;
            duration_seconds: number | null;
            /** @description Locale-free embed page path */
            embed_url: string | null;
            options: components["schemas"]["CommonOptions"];
            poster: {
                /** @description Empty for decorative images */
                alt: string;
                height: number;
                sources: {
                    srcset: string;
                    type: string;
                }[];
                src: string;
                width: number;
            } | null;
            /** @enum {string} */
            provider: "library" | "youtube";
            title: string;
            url: string;
            /** @description Embed token (library videos) */
            video: string | null;
            /** @description YouTube id (YouTube links) */
            video_id: string;
        };
        VideoStatus: {
            duplicate_of: number | null;
            /** Format: double */
            duration_seconds: number | null;
            error: string;
            id: number;
            poster: components["schemas"]["Image"] | null;
            progress: number;
            renditions: {
                [key: string]: unknown;
            }[];
            status: components["schemas"]["VideoStatusEnum"];
            /** Format: date-time */
            updated_at: string;
        };
        /**
         * @description * `uploaded` - Uploaded
         *     * `processing` - Processing
         *     * `ready` - Ready
         *     * `failed` - Failed
         * @enum {string}
         */
        VideoStatusEnum: "uploaded" | "processing" | "ready" | "failed";
        Words: {
            en: string;
            hi: string;
        };
        YouTubeVideo: {
            id: number;
            status: components["schemas"]["VideoStatusEnum"];
            youtube_id: string;
        };
        YouTubeVideoRequestRequest: {
            /** Format: double */
            duration_seconds: number;
            title: string;
            /** Format: uri */
            url: string;
        };
    };
    responses: never;
    parameters: never;
    requestBodies: never;
    headers: never;
    pathItems: never;
}
export type $defs = Record<string, never>;
export interface operations {
    auth_site_retrieve: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                client_id: string;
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
                    "application/json": components["schemas"]["SiteInfo"];
                };
            };
            /** @description Unknown site */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    blog_home: {
        parameters: {
            query?: {
                /**
                 * @description * `en` - English
                 *     * `hi` - हिन्दी
                 */
                locale?: "en" | "hi";
            };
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
                    "application/json": components["schemas"]["Blog"];
                };
            };
            /** @description Not public (draft blog, unknown article, page or filter) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    blog_articles: {
        parameters: {
            query?: {
                author?: string;
                category?: string;
                /**
                 * @description * `en` - English
                 *     * `hi` - हिन्दी
                 */
                locale?: "en" | "hi";
                page?: number;
                tag?: string;
            };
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
                    "application/json": components["schemas"]["ArticleList"];
                };
            };
            /** @description Not public (draft blog, unknown article, page or filter) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    blog_article: {
        parameters: {
            query?: {
                /**
                 * @description * `en` - English
                 *     * `hi` - हिन्दी
                 */
                locale?: "en" | "hi";
            };
            header?: never;
            path: {
                slug: string;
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
                    "application/json": components["schemas"]["ArticleDetail"];
                };
            };
            /** @description Not public (draft blog, unknown article, page or filter) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    blog_feed: {
        parameters: {
            query?: {
                /**
                 * @description * `en` - English
                 *     * `hi` - हिन्दी
                 */
                locale?: "en" | "hi";
            };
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
                    "application/json": components["schemas"]["Feed"];
                };
            };
        };
    };
    check_retrieve: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                code: string;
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
                    "application/json": components["schemas"]["Check"];
                };
            };
            /** @description No document */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    cms_page_paths: {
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
                    "application/json": components["schemas"]["PagePath"][];
                };
            };
        };
    };
    cms_page_resolve: {
        parameters: {
            query: {
                /**
                 * @description * `en` - English
                 *     * `hi` - हिन्दी
                 */
                locale?: "en" | "hi";
                /** @description Canonical path, e.g. / or /about */
                path: string;
            };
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
                    "application/json": components["schemas"]["CmsPage"];
                };
            };
            /** @description No live page at this path */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    cms_preview: {
        parameters: {
            query: {
                /** @description app_label.model, e.g. cms.homepage */
                content_type: string;
                token: string;
            };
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
                    "application/json": components["schemas"]["PreviewPayload"];
                };
            };
            /** @description preview_expired */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description preview_unavailable: the draft could not be drawn (logged) */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    cms_saved_block_preview: {
        parameters: {
            query: {
                token: string;
            };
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
                    "application/json": components["schemas"]["SavedBlockPreview"];
                };
            };
            /** @description preview_expired */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    cms_site: {
        parameters: {
            query?: {
                /**
                 * @description * `en` - English
                 *     * `hi` - हिन्दी
                 */
                locale?: "en" | "hi";
            };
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
                    "application/json": components["schemas"]["SiteChrome"];
                };
            };
        };
    };
    comment_thread: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                comment_id: number;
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
                    "application/json": components["schemas"]["Comment"];
                };
            };
            /** @description No such public content */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    comment_delete: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                comment_id: number;
            };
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
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["EngagementError"];
                };
            };
            /** @description No such public content */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    comment_edit: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                comment_id: number;
            };
            cookie?: never;
        };
        requestBody?: {
            content: {
                "application/json": components["schemas"]["PatchedCommentEditRequest"];
                "application/x-www-form-urlencoded": components["schemas"]["PatchedCommentEditRequest"];
                "multipart/form-data": components["schemas"]["PatchedCommentEditRequest"];
            };
        };
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Comment"];
                };
            };
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["EngagementError"];
                };
            };
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["EngagementError"];
                };
            };
            /** @description No such public content */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    comment_hide: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                comment_id: number;
            };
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
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["EngagementError"];
                };
            };
            /** @description No such public content */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["EngagementError"];
                };
            };
        };
    };
    comment_mark_answer: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                comment_id: number;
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
                    "application/json": components["schemas"]["Comment"];
                };
            };
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["EngagementError"];
                };
            };
            /** @description No such public content */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["EngagementError"];
                };
            };
        };
    };
    comment_unmark_answer: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                comment_id: number;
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
                    "application/json": components["schemas"]["Comment"];
                };
            };
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["EngagementError"];
                };
            };
            /** @description No such public content */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["EngagementError"];
                };
            };
        };
    };
    comment_pin: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                comment_id: number;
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
                    "application/json": components["schemas"]["Comment"];
                };
            };
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["EngagementError"];
                };
            };
            /** @description No such public content */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["EngagementError"];
                };
            };
        };
    };
    comment_unpin: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                comment_id: number;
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
                    "application/json": components["schemas"]["Comment"];
                };
            };
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["EngagementError"];
                };
            };
            /** @description No such public content */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["EngagementError"];
                };
            };
        };
    };
    comment_replies: {
        parameters: {
            query?: {
                cursor?: string;
            };
            header?: never;
            path: {
                comment_id: number;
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
                    "application/json": components["schemas"]["ReplyPage"];
                };
            };
            /** @description No such public content */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    comment_report: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                comment_id: number;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["CommentReportRequest"];
                "application/x-www-form-urlencoded": components["schemas"]["CommentReportRequest"];
                "multipart/form-data": components["schemas"]["CommentReportRequest"];
            };
        };
        responses: {
            /** @description Already reported */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Reported"];
                };
            };
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Reported"];
                };
            };
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["EngagementError"];
                };
            };
            /** @description No such public content */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    courses_catalog: {
        parameters: {
            query?: {
                /** @description lt1h | 1to5h | gt5h (OR) */
                duration?: string[];
                featured?: boolean;
                /** @description series | masterclass | text (OR) */
                format?: string[];
                /** @description en | hi | bilingual (OR) */
                language?: string[];
                /** @description beginner | intermediate | advanced | all (OR) */
                level?: string[];
                /**
                 * @description * `en` - English
                 *     * `hi` - हिन्दी
                 */
                locale?: "en" | "hi";
                /** @description 1-based; 24 per page */
                page?: number;
                /** @description Search words (slice 010) */
                q?: string;
                /** @description Default: relevance with `q`, else recommended */
                sort?: "most_watched" | "newest" | "recommended" | "relevance" | "shortest";
                /** @description Subject slugs (OR) */
                subject?: string[];
                /** @description Tag slugs (OR); for carousels, not a visible facet */
                tag?: string[];
                /** @description Return pages 1 to `page` (max 10) */
                through_page?: boolean;
            };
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
                    "application/json": components["schemas"]["Catalog"];
                };
            };
        };
    };
    courses_detail: {
        parameters: {
            query?: {
                /**
                 * @description * `en` - English
                 *     * `hi` - हिन्दी
                 */
                locale?: "en" | "hi";
            };
            header?: never;
            path: {
                slug: string;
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
                    "application/json": components["schemas"]["CourseDetail"];
                };
            };
            /** @description not_found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    courses_lesson: {
        parameters: {
            query?: {
                /**
                 * @description * `en` - English
                 *     * `hi` - हिन्दी
                 */
                locale?: "en" | "hi";
            };
            header?: never;
            path: {
                lesson: string;
                slug: string;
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
                    "application/json": components["schemas"]["LessonDetail"];
                };
            };
            /** @description not_found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    courses_paths: {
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
                    "application/json": components["schemas"]["CoursePaths"][];
                };
            };
        };
    };
    courses_rows: {
        parameters: {
            query?: {
                /**
                 * @description * `en` - English
                 *     * `hi` - हिन्दी
                 */
                locale?: "en" | "hi";
            };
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
                    "application/json": components["schemas"]["CatalogRows"];
                };
            };
        };
    };
    donation_intents_create: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: {
            content: {
                "application/json": components["schemas"]["DonationIntentCreateRequest"];
                "application/x-www-form-urlencoded": components["schemas"]["DonationIntentCreateRequest"];
                "multipart/form-data": components["schemas"]["DonationIntentCreateRequest"];
            };
        };
        responses: {
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DonationIntentCreated"];
                };
            };
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DonationIntentError"];
                };
            };
            /** @description No response body */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    engagement_summary: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                key: string;
                kind: string;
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
                    "application/json": components["schemas"]["EngagementSummary"];
                };
            };
            /** @description No such public content */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    comments_list: {
        parameters: {
            query?: {
                cursor?: string;
            };
            header?: never;
            path: {
                key: string;
                kind: string;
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
                    "application/json": components["schemas"]["CommentPage"];
                };
            };
            /** @description No such public content */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    comments_create: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                key: string;
                kind: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["CommentCreateRequest"];
                "application/x-www-form-urlencoded": components["schemas"]["CommentCreateRequest"];
                "multipart/form-data": components["schemas"]["CommentCreateRequest"];
            };
        };
        responses: {
            /** @description A repeat within 60 s */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Comment"];
                };
            };
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Comment"];
                };
            };
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["EngagementError"];
                };
            };
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["EngagementError"];
                };
            };
            /** @description No such public content */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["EngagementError"];
                };
            };
        };
    };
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
    learning_paths_list: {
        parameters: {
            query?: {
                /**
                 * @description * `en` - English
                 *     * `hi` - हिन्दी
                 */
                locale?: "en" | "hi";
            };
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
                    "application/json": components["schemas"]["PathCard"][];
                };
            };
        };
    };
    learning_paths_detail: {
        parameters: {
            query?: {
                /**
                 * @description * `en` - English
                 *     * `hi` - हिन्दी
                 */
                locale?: "en" | "hi";
            };
            header?: never;
            path: {
                slug: string;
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
                    "application/json": components["schemas"]["LearningPathDetail"];
                };
            };
            /** @description not_found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    courses_masterclass: {
        parameters: {
            query?: {
                /**
                 * @description * `en` - English
                 *     * `hi` - हिन्दी
                 */
                locale?: "en" | "hi";
            };
            header?: never;
            path: {
                slug: string;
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
                    "application/json": components["schemas"]["Masterclass"];
                };
            };
            /** @description not_found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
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
    me_bookmarks_list: {
        parameters: {
            query?: {
                /**
                 * @description * `en` - English
                 *     * `hi` - हिन्दी
                 */
                locale?: "en" | "hi";
                page?: number;
            };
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
                    "application/json": components["schemas"]["SavedItemsPage"];
                };
            };
        };
    };
    me_bookmark_save: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                key: string;
                kind: string;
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
                    "application/json": components["schemas"]["SavedState"];
                };
            };
            /** @description No such public lesson or course */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    me_bookmark_remove: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                key: string;
                kind: string;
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
                    "application/json": components["schemas"]["SavedState"];
                };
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
    me_learning_continue: {
        parameters: {
            query?: {
                /**
                 * @description * `en` - English
                 *     * `hi` - हिन्दी
                 */
                locale?: "en" | "hi";
            };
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
                    "application/json": components["schemas"]["LearningCourse"][];
                };
            };
        };
    };
    me_learning_courses: {
        parameters: {
            query: {
                /**
                 * @description * `en` - English
                 *     * `hi` - हिन्दी
                 */
                locale?: "en" | "hi";
                page?: number;
                /**
                 * @description * `in_progress` - in_progress
                 *     * `completed` - completed
                 */
                status: "in_progress" | "completed";
            };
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
                    "application/json": components["schemas"]["LearningCoursesPage"];
                };
            };
        };
    };
    me_learning_paths: {
        parameters: {
            query?: {
                /**
                 * @description * `en` - English
                 *     * `hi` - हिन्दी
                 */
                locale?: "en" | "hi";
                page?: number;
            };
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
                    "application/json": components["schemas"]["LearningPathsPage"];
                };
            };
        };
    };
    me_learning_path: {
        parameters: {
            query?: {
                /**
                 * @description * `en` - English
                 *     * `hi` - हिन्दी
                 */
                locale?: "en" | "hi";
            };
            header?: never;
            path: {
                path_key: string;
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
                    "application/json": components["schemas"]["LearningPathProgress"];
                };
            };
            /** @description No such public lesson or course */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    me_like_add: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                key: string;
                kind: string;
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
                    "application/json": components["schemas"]["LikeState"];
                };
            };
            /** @description No such public content */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    me_like_remove: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                key: string;
                kind: string;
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
                    "application/json": components["schemas"]["LikeState"];
                };
            };
            /** @description No such public content */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    me_page_edit_link: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                page_id: number;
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
                    "application/json": components["schemas"]["EditLink"];
                };
            };
            /** @description Not found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    me_profile_retrieve: {
        parameters: {
            query?: {
                lang?: "en" | "hi";
            };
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
                    "application/json": components["schemas"]["Profile"];
                };
            };
        };
    };
    me_profile_update: {
        parameters: {
            query?: {
                lang?: "en" | "hi";
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ProfileUpdateRequest"];
                "application/x-www-form-urlencoded": components["schemas"]["ProfileUpdateRequest"];
                "multipart/form-data": components["schemas"]["ProfileUpdateRequest"];
            };
        };
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Profile"];
                };
            };
        };
    };
    me_progress_courses_list: {
        parameters: {
            query: {
                /** @description Course keys, comma separated, at most 48 */
                keys: string;
                /**
                 * @description * `en` - English
                 *     * `hi` - हिन्दी
                 */
                locale?: "en" | "hi";
            };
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
                    "application/json": components["schemas"]["CourseProgressSummary"][];
                };
            };
        };
    };
    me_progress_course_retrieve: {
        parameters: {
            query?: {
                /**
                 * @description * `en` - English
                 *     * `hi` - हिन्दी
                 */
                locale?: "en" | "hi";
            };
            header?: never;
            path: {
                course_key: string;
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
                    "application/json": components["schemas"]["CourseProgressDetail"];
                };
            };
            /** @description No such public lesson or course */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    me_progress_lesson_report: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                lesson_key: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ReportRequest"];
                "application/x-www-form-urlencoded": components["schemas"]["ReportRequest"];
                "multipart/form-data": components["schemas"]["ReportRequest"];
            };
        };
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["LessonState"];
                };
            };
            /** @description No such public lesson or course */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    me_progress_lesson_complete: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                lesson_key: string;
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
                    "application/json": components["schemas"]["LessonState"];
                };
            };
            /** @description No such public lesson or course */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    me_progress_lesson_complete_undo: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                lesson_key: string;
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
                    "application/json": components["schemas"]["LessonState"];
                };
            };
            /** @description No such public lesson or course */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    me_progress_merge: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["MergeRequestRequest"];
                "application/x-www-form-urlencoded": components["schemas"]["MergeRequestRequest"];
                "multipart/form-data": components["schemas"]["MergeRequestRequest"];
            };
        };
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["MergeResult"];
                };
            };
        };
    };
    me_prompts_create: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["PromptRequest"];
                "application/x-www-form-urlencoded": components["schemas"]["PromptRequest"];
                "multipart/form-data": components["schemas"]["PromptRequest"];
            };
        };
        responses: {
            /** @description Recorded */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    me_question_suggestions_list: {
        parameters: {
            query?: {
                cursor?: string;
                /**
                 * @description * `en` - English
                 *     * `hi` - हिन्दी
                 */
                locale?: "en" | "hi";
            };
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
                    "application/json": components["schemas"]["SuggestionPage"];
                };
            };
        };
    };
    me_question_suggestions_create: {
        parameters: {
            query?: {
                /**
                 * @description * `en` - English
                 *     * `hi` - हिन्दी
                 */
                locale?: "en" | "hi";
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["SuggestionCreateRequest"];
                "application/x-www-form-urlencoded": components["schemas"]["SuggestionCreateRequest"];
                "multipart/form-data": components["schemas"]["SuggestionCreateRequest"];
            };
        };
        responses: {
            /** @description A repeat within 10 minutes */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Suggestion"];
                };
            };
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Suggestion"];
                };
            };
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["QaError"];
                };
            };
        };
    };
    me_question_suggestions_update: {
        parameters: {
            query?: {
                /**
                 * @description * `en` - English
                 *     * `hi` - हिन्दी
                 */
                locale?: "en" | "hi";
            };
            header?: never;
            path: {
                suggestion_id: number;
            };
            cookie?: never;
        };
        requestBody?: {
            content: {
                "application/json": components["schemas"]["PatchedSuggestionUpdateRequest"];
                "application/x-www-form-urlencoded": components["schemas"]["PatchedSuggestionUpdateRequest"];
                "multipart/form-data": components["schemas"]["PatchedSuggestionUpdateRequest"];
            };
        };
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Suggestion"];
                };
            };
            /** @description not_found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["QaError"];
                };
            };
        };
    };
    me_question_suggestions_withdraw: {
        parameters: {
            query?: {
                /**
                 * @description * `en` - English
                 *     * `hi` - हिन्दी
                 */
                locale?: "en" | "hi";
            };
            header?: never;
            path: {
                suggestion_id: number;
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
                    "application/json": components["schemas"]["Suggestion"];
                };
            };
            /** @description not_found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["QaError"];
                };
            };
        };
    };
    me_session: {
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
                    "application/json": components["schemas"]["Session"];
                };
            };
        };
    };
    me_telegram_retrieve: {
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
                    "application/json": components["schemas"]["TelegramState"];
                };
            };
            /** @description Not available */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    me_telegram_destroy: {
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
    me_telegram_update: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: {
            content: {
                "application/json": components["schemas"]["PatchedTelegramUpdateRequest"];
                "application/x-www-form-urlencoded": components["schemas"]["PatchedTelegramUpdateRequest"];
                "multipart/form-data": components["schemas"]["PatchedTelegramUpdateRequest"];
            };
        };
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["TelegramState"];
                };
            };
            /** @description Not connected */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    me_telegram_code_create: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["TelegramCodeRequestRequest"];
                "application/x-www-form-urlencoded": components["schemas"]["TelegramCodeRequestRequest"];
                "multipart/form-data": components["schemas"]["TelegramCodeRequestRequest"];
            };
        };
        responses: {
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["TelegramCode"];
                };
            };
            /** @description Not available */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Already connected */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    me_telegram_groups_list: {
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
                    "application/json": components["schemas"]["TelegramGroup"][];
                };
            };
            /** @description Not available */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    questions_list: {
        parameters: {
            query?: {
                /**
                 * @description * `en` - English
                 *     * `hi` - हिन्दी
                 */
                locale?: "en" | "hi";
                /** @description 1-based; 12 per page */
                page?: number;
                /** @description Words to search for */
                q?: string;
                /**
                 * @description * `newest` - newest
                 *     * `liked` - liked
                 */
                sort?: "newest" | "liked";
                /** @description Subject slug */
                subject?: string;
                /** @description Tag slug */
                tag?: string;
                /** @description Return pages 1 to `page` (max 10) */
                through_page?: boolean;
            };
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
                    "application/json": components["schemas"]["QuestionList"];
                };
            };
        };
    };
    questions_detail: {
        parameters: {
            query?: {
                /**
                 * @description * `en` - English
                 *     * `hi` - हिन्दी
                 */
                locale?: "en" | "hi";
            };
            header?: never;
            path: {
                slug: string;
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
                    "application/json": components["schemas"]["QuestionDetail"];
                };
            };
            /** @description not_found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    questions_similar: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["SimilarRequestRequest"];
                "application/x-www-form-urlencoded": components["schemas"]["SimilarRequestRequest"];
                "multipart/form-data": components["schemas"]["SimilarRequestRequest"];
            };
        };
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SimilarQuestions"];
                };
            };
            /** @description too_short */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    redirects_resolve: {
        parameters: {
            query: {
                /** @description Locale-free path, e.g. /courses/old */
                path: string;
            };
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
                    "application/json": components["schemas"]["Redirect"];
                };
            };
            /** @description not_found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    search_preview: {
        parameters: {
            query: {
                /**
                 * @description * `en` - English
                 *     * `hi` - हिन्दी
                 */
                locale?: "en" | "hi";
                /** @description Cut to 200 characters */
                q: string;
            };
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
                    "application/json": components["schemas"]["SearchPreview"];
                };
            };
            /** @description query_too_short */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SearchError"];
                };
            };
        };
    };
    search_kind: {
        parameters: {
            query: {
                /**
                 * @description * `en` - English
                 *     * `hi` - हिन्दी
                 */
                locale?: "en" | "hi";
                page?: number;
                /** @description Cut to 200 characters */
                q: string;
            };
            header?: never;
            path: {
                kind: "article" | "course" | "lesson" | "path" | "question";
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
                    "application/json": components["schemas"]["SearchPage"];
                };
            };
            /** @description query_too_short */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SearchError"];
                };
            };
            /** @description No response body */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    seo_sitemap: {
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
                    "application/json": components["schemas"]["SitemapIndex"];
                };
            };
        };
    };
    seo_sitemap_section: {
        parameters: {
            query?: {
                page?: number;
            };
            header?: never;
            path: {
                section: string;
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
                    "application/json": components["schemas"]["SitemapSectionEntries"];
                };
            };
        };
    };
    setu_retrieve: {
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
                    "application/json": components["schemas"]["Setu"];
                };
            };
        };
    };
    setu_applications_create: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "multipart/form-data": components["schemas"]["ApplicationFormRequest"];
            };
        };
        responses: {
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Accepted"];
                };
            };
            /** @description Not open to this member */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description telegram_missing, already_waiting */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    setu_applications_retrieve: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                slug: string;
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
                    "application/json": components["schemas"]["Application"];
                };
            };
        };
    };
    setu_applications_update: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                slug: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "multipart/form-data": components["schemas"]["ApplicationFormRequest"];
            };
        };
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Accepted"];
                };
            };
            /** @description already_decided, already_waiting */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    setu_centre_retrieve: {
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
                    "application/json": components["schemas"]["Centre"];
                };
            };
            /** @description No centre */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    setu_code_create: {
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
            /** @description telegram_missing */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    setu_code_check: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["StepCheckRequest"];
                "application/x-www-form-urlencoded": components["schemas"]["StepCheckRequest"];
                "multipart/form-data": components["schemas"]["StepCheckRequest"];
            };
        };
        responses: {
            /** @description No response body */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description code: wrong, expired */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    setu_institutes_retrieve: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                slug: string;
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
                    "application/json": components["schemas"]["Institute"];
                };
            };
        };
    };
    setu_institutes_update: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                slug: string;
            };
            cookie?: never;
        };
        requestBody?: {
            content: {
                "application/json": components["schemas"]["PatchedDetailsRequest"];
                "application/x-www-form-urlencoded": components["schemas"]["PatchedDetailsRequest"];
                "multipart/form-data": components["schemas"]["PatchedDetailsRequest"];
            };
        };
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Institute"];
                };
            };
        };
    };
    setu_batches_list: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                slug: string;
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
                    "application/json": components["schemas"]["Batch"][];
                };
            };
        };
    };
    setu_batches_create: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                slug: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["BatchWriteRequest"];
                "application/x-www-form-urlencoded": components["schemas"]["BatchWriteRequest"];
                "multipart/form-data": components["schemas"]["BatchWriteRequest"];
            };
        };
        responses: {
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Batch"];
                };
            };
            /** @description `code`: which rule said no */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    setu_batches_destroy: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                id: number;
                slug: string;
            };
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
            /** @description `code`: which rule said no */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    setu_batches_update: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                id: number;
                slug: string;
            };
            cookie?: never;
        };
        requestBody?: {
            content: {
                "application/json": components["schemas"]["PatchedBatchWriteRequest"];
                "application/x-www-form-urlencoded": components["schemas"]["PatchedBatchWriteRequest"];
                "multipart/form-data": components["schemas"]["PatchedBatchWriteRequest"];
            };
        };
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Batch"];
                };
            };
            /** @description `code`: which rule said no */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    setu_attendance_download: {
        parameters: {
            query?: {
                /** @description YYYY-MM; this month when left out */
                month?: string;
            };
            header?: never;
            path: {
                id: number;
                slug: string;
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
                    "text/csv": string;
                };
            };
        };
    };
    setu_attendance_pdf: {
        parameters: {
            query?: {
                language?: "en" | "hi";
                /** @description YYYY-MM; this month when left out */
                month?: string;
            };
            header?: never;
            path: {
                id: number;
                slug: string;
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
                    "application/pdf": string;
                };
            };
        };
    };
    setu_batches_cards: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                id: number;
                slug: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["CardsWriteRequest"];
                "application/x-www-form-urlencoded": components["schemas"]["CardsWriteRequest"];
                "multipart/form-data": components["schemas"]["CardsWriteRequest"];
            };
        };
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/pdf": string;
                };
            };
            /** @description `code`: which rule said no */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    setu_day_retrieve: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                day: string;
                id: number;
                slug: string;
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
                    "application/json": components["schemas"]["Day"];
                };
            };
        };
    };
    setu_day_save: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                day: string;
                id: number;
                slug: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["DayWriteRequest"];
                "application/x-www-form-urlencoded": components["schemas"]["DayWriteRequest"];
                "multipart/form-data": components["schemas"]["DayWriteRequest"];
            };
        };
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Day"];
                };
            };
            /** @description `code`: which rule said no */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    setu_day_log: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                day: string;
                id: number;
                slug: string;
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
                    "application/json": components["schemas"]["DayLog"][];
                };
            };
        };
    };
    setu_batches_photo: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                id: number;
                paper: number;
                slug: string;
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
                    "image/jpeg": string;
                };
            };
        };
    };
    setu_batches_students: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                id: number;
                slug: string;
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
                    "application/json": components["schemas"]["Classmate"][];
                };
            };
        };
    };
    setu_courses_list: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                slug: string;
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
                    "application/json": components["schemas"]["Course"][];
                };
            };
        };
    };
    setu_courses_create: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                slug: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["CourseRequest"];
                "application/x-www-form-urlencoded": components["schemas"]["CourseRequest"];
                "multipart/form-data": components["schemas"]["CourseRequest"];
            };
        };
        responses: {
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Course"];
                };
            };
            /** @description `code`: which rule said no */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    setu_courses_destroy: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                id: number;
                slug: string;
            };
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
            /** @description `code`: which rule said no */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    setu_courses_update: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                id: number;
                slug: string;
            };
            cookie?: never;
        };
        requestBody?: {
            content: {
                "application/json": components["schemas"]["PatchedCourseRequest"];
                "application/x-www-form-urlencoded": components["schemas"]["PatchedCourseRequest"];
                "multipart/form-data": components["schemas"]["PatchedCourseRequest"];
            };
        };
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Course"];
                };
            };
            /** @description `code`: which rule said no */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    setu_documents_list: {
        parameters: {
            query?: {
                cancelled?: boolean;
                kind?: "admission" | "card" | "receipt" | "studies";
                /** @description YYYY-MM */
                month?: string;
                page?: number;
                /** @description Name or number */
                q?: string;
                student?: number;
            };
            header?: never;
            path: {
                slug: string;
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
                    "application/json": components["schemas"]["Documents"];
                };
            };
        };
    };
    setu_documents_pdf: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                id: number;
                slug: string;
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
                    "application/pdf": string;
                };
            };
        };
    };
    setu_documents_retrieve: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                id: number;
                slug: string;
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
                    "application/json": components["schemas"]["Document"];
                };
            };
        };
    };
    setu_documents_cancel: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                id: number;
                slug: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["CancelRequest"];
                "application/x-www-form-urlencoded": components["schemas"]["CancelRequest"];
                "multipart/form-data": components["schemas"]["CancelRequest"];
            };
        };
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Document"];
                };
            };
            /** @description `code`: which rule said no */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    setu_receipts_create: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                slug: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ReceiptWriteRequest"];
                "application/x-www-form-urlencoded": components["schemas"]["ReceiptWriteRequest"];
                "multipart/form-data": components["schemas"]["ReceiptWriteRequest"];
            };
        };
        responses: {
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Made"];
                };
            };
            /** @description `code`: which rule said no */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    setu_documents_settings: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                slug: string;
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
                    "application/json": components["schemas"]["DocumentSettings"];
                };
            };
        };
    };
    setu_documents_settings_update: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                slug: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["DocumentSettingsRequest"];
                "application/x-www-form-urlencoded": components["schemas"]["DocumentSettingsRequest"];
                "multipart/form-data": components["schemas"]["DocumentSettingsRequest"];
            };
        };
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DocumentSettings"];
                };
            };
        };
    };
    setu_form_pdf: {
        parameters: {
            query?: {
                language?: "en" | "hi";
            };
            header?: never;
            path: {
                slug: string;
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
                    "application/pdf": string;
                };
            };
        };
    };
    setu_form_retrieve: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                slug: string;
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
                    "application/json": components["schemas"]["Form"];
                };
            };
        };
    };
    setu_form_update: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                slug: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["FormWriteRequest"];
                "application/x-www-form-urlencoded": components["schemas"]["FormWriteRequest"];
                "multipart/form-data": components["schemas"]["FormWriteRequest"];
            };
        };
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Form"];
                };
            };
        };
    };
    setu_invites_list: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                slug: string;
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
                    "application/json": components["schemas"]["Invite"][];
                };
            };
        };
    };
    setu_invites_create: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                slug: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["InviteRequestRequest"];
                "application/x-www-form-urlencoded": components["schemas"]["InviteRequestRequest"];
                "multipart/form-data": components["schemas"]["InviteRequestRequest"];
            };
        };
        responses: {
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["NewInvite"];
                };
            };
        };
    };
    setu_invites_destroy: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                id: number;
                slug: string;
            };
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
    setu_page_retrieve: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                slug: string;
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
                    "application/json": components["schemas"]["Page"];
                };
            };
        };
    };
    setu_page_update: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                slug: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["PageContentRequest"];
                "application/x-www-form-urlencoded": components["schemas"]["PageContentRequest"];
                "multipart/form-data": components["schemas"]["PageContentRequest"];
            };
        };
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Page"];
                };
            };
            /** @description `code`: which rule said no */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    setu_page_pictures_create: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                slug: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "multipart/form-data": components["schemas"]["PageFileFormRequest"];
            };
        };
        responses: {
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PageFile"];
                };
            };
            /** @description `code`: which rule said no */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    setu_page_pictures_retrieve: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                id: number;
                slug: string;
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
                    "image/jpeg": string;
                };
            };
        };
    };
    setu_page_send: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                slug: string;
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
                    "application/json": components["schemas"]["Page"];
                };
            };
            /** @description `code`: which rule said no */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    setu_people_list: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                slug: string;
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
                    "application/json": components["schemas"]["Person"][];
                };
            };
        };
    };
    setu_people_destroy: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                id: number;
                slug: string;
            };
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
            /** @description last_head */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    setu_people_update: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                id: number;
                slug: string;
            };
            cookie?: never;
        };
        requestBody?: {
            content: {
                "application/json": components["schemas"]["PatchedRolesRequest"];
                "application/x-www-form-urlencoded": components["schemas"]["PatchedRolesRequest"];
                "multipart/form-data": components["schemas"]["PatchedRolesRequest"];
            };
        };
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Person"];
                };
            };
            /** @description last_head */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    setu_receipts_download: {
        parameters: {
            query?: {
                from?: string;
                language?: "en" | "hi";
                to?: string;
            };
            header?: never;
            path: {
                slug: string;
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
                    "text/csv": string;
                };
            };
        };
    };
    setu_records_list: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                slug: string;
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
                    "application/json": components["schemas"]["Record"][];
                };
            };
        };
    };
    setu_registrations_list: {
        parameters: {
            query?: {
                status?: "accepted" | "contact" | "declined" | "new" | "waiting";
            };
            header?: never;
            path: {
                slug: string;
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
                    "application/json": components["schemas"]["Registrations"];
                };
            };
        };
    };
    setu_registrations_retrieve: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                id: number;
                slug: string;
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
                    "application/json": components["schemas"]["Registration"];
                };
            };
        };
    };
    setu_registrations_accept: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                id: number;
                slug: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["SeatRequest"];
                "application/x-www-form-urlencoded": components["schemas"]["SeatRequest"];
                "multipart/form-data": components["schemas"]["SeatRequest"];
            };
        };
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Student"];
                };
            };
            /** @description `code`: which rule said no */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    setu_registrations_contact: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                id: number;
                slug: string;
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
                    "application/json": components["schemas"]["Registration"];
                };
            };
            /** @description `code`: which rule said no */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    setu_registrations_decline: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                id: number;
                slug: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ReasonRequest"];
                "application/x-www-form-urlencoded": components["schemas"]["ReasonRequest"];
                "multipart/form-data": components["schemas"]["ReasonRequest"];
            };
        };
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Registration"];
                };
            };
            /** @description `code`: which rule said no */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    setu_registrations_waiting: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                id: number;
                slug: string;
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
                    "application/json": components["schemas"]["Registration"];
                };
            };
            /** @description `code`: which rule said no */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    setu_students_download: {
        parameters: {
            query?: {
                language?: "en" | "hi";
            };
            header?: never;
            path: {
                slug: string;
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
                    "text/csv": string;
                };
            };
        };
    };
    setu_students_list: {
        parameters: {
            query?: {
                batch?: number;
                course?: number;
                page?: number;
                q?: string;
                status?: "active" | "left";
            };
            header?: never;
            path: {
                slug: string;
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
                    "application/json": components["schemas"]["Students"];
                };
            };
        };
    };
    setu_students_create: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                slug: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["AddRequest"];
                "application/x-www-form-urlencoded": components["schemas"]["AddRequest"];
                "multipart/form-data": components["schemas"]["AddRequest"];
            };
        };
        responses: {
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Student"];
                };
            };
            /** @description `code`: which rule said no */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    setu_students_retrieve: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                id: number;
                slug: string;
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
                    "application/json": components["schemas"]["Student"];
                };
            };
        };
    };
    setu_students_destroy: {
        parameters: {
            query: {
                reason: string;
            };
            header?: never;
            path: {
                id: number;
                slug: string;
            };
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
            /** @description `code`: which rule said no */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    setu_students_update: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                id: number;
                slug: string;
            };
            cookie?: never;
        };
        requestBody?: {
            content: {
                "application/json": components["schemas"]["PatchedStudentWriteRequest"];
                "application/x-www-form-urlencoded": components["schemas"]["PatchedStudentWriteRequest"];
                "multipart/form-data": components["schemas"]["PatchedStudentWriteRequest"];
            };
        };
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Student"];
                };
            };
            /** @description `code`: which rule said no */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    setu_students_disconnect: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                access: number;
                id: number;
                slug: string;
            };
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
    setu_students_admission_create: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                id: number;
                slug: string;
            };
            cookie?: never;
        };
        requestBody?: {
            content: {
                "application/json": components["schemas"]["LetterWriteRequest"];
                "application/x-www-form-urlencoded": components["schemas"]["LetterWriteRequest"];
                "multipart/form-data": components["schemas"]["LetterWriteRequest"];
            };
        };
        responses: {
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Made"];
                };
            };
            /** @description `code`: which rule said no */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    setu_students_card_create: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                id: number;
                slug: string;
            };
            cookie?: never;
        };
        requestBody?: {
            content: {
                "application/json": components["schemas"]["LetterWriteRequest"];
                "application/x-www-form-urlencoded": components["schemas"]["LetterWriteRequest"];
                "multipart/form-data": components["schemas"]["LetterWriteRequest"];
            };
        };
        responses: {
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Made"];
                };
            };
            /** @description `code`: which rule said no */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    setu_students_studies_create: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                id: number;
                slug: string;
            };
            cookie?: never;
        };
        requestBody?: {
            content: {
                "application/json": components["schemas"]["LetterWriteRequest"];
                "application/x-www-form-urlencoded": components["schemas"]["LetterWriteRequest"];
                "multipart/form-data": components["schemas"]["LetterWriteRequest"];
            };
        };
        responses: {
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Made"];
                };
            };
            /** @description `code`: which rule said no */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    setu_students_form: {
        parameters: {
            query?: {
                language?: "en" | "hi";
            };
            header?: never;
            path: {
                id: number;
                slug: string;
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
                    "application/pdf": string;
                };
            };
        };
    };
    setu_students_log: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                id: number;
                slug: string;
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
                    "application/json": components["schemas"]["StudentLog"][];
                };
            };
        };
    };
    setu_students_papers_create: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                id: number;
                slug: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "multipart/form-data": components["schemas"]["StudentPaperFormRequest"];
            };
        };
        responses: {
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["StudentPaper"];
                };
            };
            /** @description `code`: which rule said no */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    setu_students_papers_retrieve: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                id: number;
                paper: number;
                slug: string;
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
                    "application/pdf": string;
                    "image/jpeg": string;
                };
            };
        };
    };
    setu_students_papers_destroy: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                id: number;
                paper: number;
                slug: string;
            };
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
    setu_students_slip: {
        parameters: {
            query?: {
                language?: "en" | "hi";
            };
            header?: never;
            path: {
                id: number;
                slug: string;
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
                    "application/pdf": string;
                };
            };
        };
    };
    setu_today: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                slug: string;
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
                    "application/json": components["schemas"]["Today"];
                };
            };
        };
    };
    setu_invitation_retrieve: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                token: string;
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
                    "application/json": components["schemas"]["Invitation"];
                };
            };
            /** @description Used, expired or wrong */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    setu_invitation_accept: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                token: string;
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
                    "application/json": components["schemas"]["Accepted"];
                };
            };
            /** @description Used, expired or wrong */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    setu_join_retrieve: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                code: string;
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
                    "application/json": components["schemas"]["Slip"];
                };
            };
            /** @description Wrong, used or old */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    setu_join_create: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                code: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["JoinRequest"];
                "application/x-www-form-urlencoded": components["schemas"]["JoinRequest"];
                "multipart/form-data": components["schemas"]["JoinRequest"];
            };
        };
        responses: {
            /** @description No response body */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description `code`: which rule said no */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    setu_my_registrations_list: {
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
                    "application/json": components["schemas"]["MyRegistration"][];
                };
            };
        };
    };
    setu_my_registrations_retrieve: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                id: number;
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
                    "application/json": components["schemas"]["MyRegistrationForm"];
                };
            };
        };
    };
    setu_my_registrations_update: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                id: number;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["SendRequest"];
                "application/x-www-form-urlencoded": components["schemas"]["SendRequest"];
                "multipart/form-data": components["schemas"]["SendRequest"];
            };
        };
        responses: {
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Sent"];
                };
            };
            /** @description `code`: which rule said no */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    setu_my_registrations_destroy: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                id: number;
            };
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
            /** @description `code`: which rule said no */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    setu_my_students_list: {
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
                    "application/json": components["schemas"]["MyStudent"][];
                };
            };
        };
    };
    setu_my_document_pdf: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                doc: number;
                id: number;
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
                    "application/pdf": string;
                };
            };
        };
    };
    setu_open_retrieve: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                slug: string;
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
                    "application/json": components["schemas"]["OpenInstitute"];
                };
            };
            /** @description Not open */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    setu_open_picture: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                id: number;
                slug: string;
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
                    "image/jpeg": string;
                };
            };
        };
    };
    setu_open_register: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                slug: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["SendRequest"];
                "application/x-www-form-urlencoded": components["schemas"]["SendRequest"];
                "multipart/form-data": components["schemas"]["SendRequest"];
            };
        };
        responses: {
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Sent"];
                };
            };
            /** @description `code`: which rule said no */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    share_events_create: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ShareEventCreateRequest"];
                "application/x-www-form-urlencoded": components["schemas"]["ShareEventCreateRequest"];
                "multipart/form-data": components["schemas"]["ShareEventCreateRequest"];
            };
        };
        responses: {
            /** @description No response body */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description No response body */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description No response body */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description No response body */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    subjects_list: {
        parameters: {
            query?: {
                /**
                 * @description * `en` - English
                 *     * `hi` - हिन्दी
                 */
                locale?: "en" | "hi";
            };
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
                    "application/json": components["schemas"]["Subject"][];
                };
            };
        };
    };
    subjects_detail: {
        parameters: {
            query?: {
                /**
                 * @description * `en` - English
                 *     * `hi` - हिन्दी
                 */
                locale?: "en" | "hi";
            };
            header?: never;
            path: {
                slug: string;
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
                    "application/json": components["schemas"]["SubjectDetail"];
                };
            };
            /** @description not_found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
        };
    };
    videos_retry: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                id: number;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            202: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["VideoStatus"];
                };
            };
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Error"];
                };
            };
        };
    };
    videos_status: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                id: number;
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
                    "application/json": components["schemas"]["VideoStatus"];
                };
            };
        };
    };
    videos_embed: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                token: string;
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
                    "application/json": components["schemas"]["Playable"];
                };
            };
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Error"];
                };
            };
        };
    };
    videos_upload_ticket: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["UploadTicketRequestRequest"];
                "application/x-www-form-urlencoded": components["schemas"]["UploadTicketRequestRequest"];
                "multipart/form-data": components["schemas"]["UploadTicketRequestRequest"];
            };
        };
        responses: {
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["UploadTicket"];
                };
            };
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Error"];
                };
            };
        };
    };
    videos_by_upload: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                upload_id: string;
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
                    "application/json": components["schemas"]["VideoStatus"];
                };
            };
        };
    };
    videos_add_youtube: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["YouTubeVideoRequestRequest"];
                "application/x-www-form-urlencoded": components["schemas"]["YouTubeVideoRequestRequest"];
                "multipart/form-data": components["schemas"]["YouTubeVideoRequestRequest"];
            };
        };
        responses: {
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["YouTubeVideo"];
                };
            };
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Error"];
                };
            };
        };
    };
}
