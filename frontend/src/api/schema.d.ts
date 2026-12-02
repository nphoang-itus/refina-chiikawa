export interface paths {
    "/healthz": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Health */
        get: operations["health_healthz_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/practice": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Practice */
        post: operations["practice_api_practice_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/scenarios": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** List Scenarios */
        get: operations["list_scenarios_api_scenarios_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/session": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post?: never;
        /** Delete Session */
        delete: operations["delete_session_api_session_delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/reviews": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Create Review */
        post: operations["create_review_api_reviews_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/reviews/{report_id}/recheck": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Recheck Review */
        post: operations["recheck_review_api_reviews__report_id__recheck_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/reviews/{report_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Get Review */
        get: operations["get_review_api_reviews__report_id__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/auth/google/start": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Google Start */
        get: operations["google_start_api_auth_google_start_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/auth/google/callback": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Google Callback */
        get: operations["google_callback_api_auth_google_callback_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/auth/sign-out": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Sign Out */
        post: operations["sign_out_api_auth_sign_out_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/me": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Me */
        get: operations["me_api_me_get"];
        put?: never;
        post?: never;
        /** Delete Me */
        delete: operations["delete_me_api_me_delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/me/settings": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /** Update Settings */
        put: operations["update_settings_api_me_settings_put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/me/export": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Export */
        get: operations["export_api_me_export_get"];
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
        /** BudgetRules */
        BudgetRules: {
            /** Presets Vnd */
            presets_vnd: number[];
            /** Default Vnd */
            default_vnd: number;
            /** Min Vnd */
            min_vnd: number;
            /** Max Vnd */
            max_vnd: number;
        };
        /** CheckedSourceOut */
        CheckedSourceOut: {
            /** Url */
            url: string;
            /** Title */
            title: string;
            /** Authority */
            authority: string;
            /** Read */
            read: boolean;
            /**
             * Read Via
             * @enum {string}
             */
            read_via: "fetch" | "search_text";
        };
        /** ClaimOut */
        ClaimOut: {
            /** Id */
            id: string;
            /** Text */
            text: string;
            /** Original Span */
            original_span: string;
            /**
             * Type
             * @enum {string}
             */
            type: "fact" | "opinion" | "forecast";
            /** Checked */
            checked: boolean;
            /** Verdict */
            verdict: ("confirmed" | "refuted" | "conflicting" | "not_enough_evidence") | null;
            /** Explanation */
            explanation: string | null;
            /** Explanation Key */
            explanation_key: string | null;
            /** Leak Note Key */
            leak_note_key: string | null;
            /** Evidence */
            evidence: components["schemas"]["EvidenceOut"][];
        };
        /**
         * ClientRules
         * @description Config the page needs (F2, F3): input bounds and run polling.
         */
        ClientRules: {
            /** Text Min Chars */
            text_min_chars: number;
            /** Text Max Chars */
            text_max_chars: number;
            /** Reason Max Chars */
            reason_max_chars: number;
            /** Poll Interval S */
            poll_interval_s: number;
            /** Still Running After S */
            still_running_after_s: number;
        };
        /** ConsequencesOut */
        ConsequencesOut: {
            /** Allocation Pct */
            allocation_pct: number;
            favourable: components["schemas"]["OutcomeOut"];
            adverse: components["schemas"]["OutcomeOut"];
        };
        /** Done */
        Done: {
            /**
             * State
             * @default done
             * @constant
             */
            state: "done";
            report: components["schemas"]["Report"];
        };
        /** ErrorDetail */
        ErrorDetail: {
            /** Code */
            code: string;
            /** Message Key */
            message_key: string;
            /** Reason */
            reason?: string | null;
            /** Request Id */
            request_id?: string | null;
        };
        /** ErrorEnvelope */
        ErrorEnvelope: {
            error: components["schemas"]["ErrorDetail"];
        };
        /** EvidenceItem */
        EvidenceItem: {
            /** Label */
            label: string;
            /** Title */
            title: string;
            /** Text */
            text: string;
        };
        /** EvidenceOut */
        EvidenceOut: {
            /** Url */
            url: string;
            /** Title */
            title: string;
            /** Authority */
            authority: string;
            /** Date */
            date: string | null;
            /**
             * Date Kind
             * @enum {string}
             */
            date_kind: "published" | "event" | "unknown";
            /**
             * Retrieved At
             * Format: date-time
             */
            retrieved_at: string;
            /**
             * Stance
             * @enum {string}
             */
            stance: "supports" | "refutes";
            /** Sentence Ids */
            sentence_ids: number[];
            /** Excerpt */
            excerpt: string;
            /**
             * Role
             * @enum {string}
             */
            role: "decisive" | "context";
            /** Note Key */
            note_key: string | null;
        };
        /** Failed */
        Failed: {
            /**
             * State
             * @default failed
             * @constant
             */
            state: "failed";
            error: components["schemas"]["ErrorDetail"];
        };
        /** @enum {string} */
        FallbackReason: "no_consent" | "ai_unavailable" | "invalid_output";
        /** HTTPValidationError */
        HTTPValidationError: {
            /** Detail */
            detail?: components["schemas"]["ValidationError"][];
        };
        /** HealthStatus */
        HealthStatus: {
            /**
             * Status
             * @default ok
             * @constant
             */
            status: "ok";
            /**
             * Db
             * @default ok
             * @constant
             */
            db: "ok";
        };
        /** LimitationOut */
        LimitationOut: {
            /**
             * Code
             * @enum {string}
             */
            code: "cap_reached" | "claims_truncated" | "claim_dropped" | "search_failed" | "no_relevant_result" | "source_unreadable" | "source_truncated" | "fetch_blocked" | "evidence_failed" | "budget_reached" | "timeout";
            /** Detail Key */
            detail_key: string;
        };
        /** MeResponse */
        MeResponse: {
            /** Signed In */
            signed_in: boolean;
            /** Signin Available */
            signin_available: boolean;
            /** Store Reasons */
            store_reasons?: boolean | null;
            /** Created At */
            created_at?: string | null;
        };
        /** OutcomeOut */
        OutcomeOut: {
            /** Return */
            return: number;
            /** Allocated Vnd */
            allocated_vnd: number;
            /** Total Vnd */
            total_vnd: number;
        };
        /** PracticeRequest */
        PracticeRequest: {
            /** Scenario Id */
            scenario_id: string;
            /**
             * Choice
             * @enum {string}
             */
            choice: "wait" | "decline" | "allocate";
            /** Virtual Budget Vnd */
            virtual_budget_vnd: number;
            /** Allocation Vnd */
            allocation_vnd: number;
            reason?: components["schemas"]["ReasonIn"] | null;
            /**
             * Ai Consent
             * @default false
             */
            ai_consent: boolean;
        };
        /** PracticeResponse */
        PracticeResponse: {
            consequences: components["schemas"]["ConsequencesOut"];
            reflection: components["schemas"]["ReflectionOut"] | null;
            reflection_mode: components["schemas"]["ReflectionMode"];
            fallback_reason: components["schemas"]["FallbackReason"] | null;
        };
        /** Reason */
        Reason: {
            /** Id */
            id: string;
            /** Text */
            text: string;
        };
        /** ReasonIn */
        ReasonIn: {
            /** Preset Id */
            preset_id?: string | null;
            /** Text */
            text?: string | null;
        };
        /** @enum {string} */
        ReflectionMode: "none" | "ai" | "curated";
        /** ReflectionOut */
        ReflectionOut: {
            /** Text */
            text: string;
            /** Question */
            question: string;
            /** Span */
            span: string | null;
        };
        /** Report */
        Report: {
            /** Id */
            id: string;
            /** Prior Id */
            prior_id: string | null;
            /**
             * Checked At
             * Format: date-time
             */
            checked_at: string;
            /**
             * Status
             * @enum {string}
             */
            status: "done" | "incomplete";
            /**
             * Coverage
             * @enum {string}
             */
            coverage: "complete" | "partial" | "unavailable";
            /**
             * Source Mode
             * @enum {string}
             */
            source_mode: "live" | "cache";
            summary: components["schemas"]["SummaryOut"];
            /** Checked Sources */
            checked_sources: components["schemas"]["CheckedSourceOut"][];
            /** Limitations */
            limitations: components["schemas"]["LimitationOut"][];
            /** Claims */
            claims: components["schemas"]["ClaimOut"][];
            /** Persuasion Signals */
            persuasion_signals: components["schemas"]["SignalOut"][];
            /** Consequence Question */
            consequence_question: boolean;
        };
        /** ReturnsOut */
        ReturnsOut: {
            /** Favourable Bp */
            favourable_bp: number;
            /** Adverse Bp */
            adverse_bp: number;
        };
        /** Reused */
        Reused: {
            /** Report Id */
            report_id: string;
            /**
             * Reused
             * @default true
             * @constant
             */
            reused: true;
            /**
             * State
             * @enum {string}
             */
            state: "running" | "done";
        };
        /** ReviewInput */
        ReviewInput: {
            /** Text */
            text: string;
            /** Ai Consent */
            ai_consent: boolean;
        };
        /** Running */
        Running: {
            /**
             * State
             * @default running
             * @constant
             */
            state: "running";
            stage: components["schemas"]["Stage"];
        };
        /** ScenarioOut */
        ScenarioOut: {
            /** Id */
            id: string;
            /** Order */
            order: number;
            /** Topic */
            topic: string;
            /** Title */
            title: string;
            /** Label */
            label: string;
            /** Setup */
            setup: components["schemas"]["SetupItem"][];
            /** Evidence */
            evidence: components["schemas"]["EvidenceItem"][];
            returns: components["schemas"]["ReturnsOut"];
            /** Reasons */
            reasons: components["schemas"]["Reason"][];
            transfer: components["schemas"]["Transfer"] | null;
        };
        /** ScenariosResponse */
        ScenariosResponse: {
            /** Scenarios */
            scenarios: components["schemas"]["ScenarioOut"][];
            budget: components["schemas"]["BudgetRules"];
            client: components["schemas"]["ClientRules"];
        };
        /** SettingsRequest */
        SettingsRequest: {
            /** Store Reasons */
            store_reasons: boolean;
        };
        /** SettingsResponse */
        SettingsResponse: {
            /** Store Reasons */
            store_reasons: boolean;
        };
        /** SetupItem */
        SetupItem: {
            /**
             * Kind
             * @enum {string}
             */
            kind: "message" | "post" | "note";
            /** Author */
            author: string;
            /** Text */
            text: string;
        };
        /** SignalOut */
        SignalOut: {
            /** Type */
            type: string;
            /** Span */
            span: string;
            /** Explanation Key */
            explanation_key: string;
        };
        /** @enum {string} */
        Stage: "analysing" | "searching" | "reading" | "preparing";
        /** Started */
        Started: {
            /** Report Id */
            report_id: string;
            /**
             * Reused
             * @default false
             * @constant
             */
            reused: false;
            /**
             * State
             * @default running
             * @constant
             */
            state: "running";
            /**
             * Stage
             * @default analysing
             * @constant
             */
            stage: "analysing";
        };
        /** SummaryOut */
        SummaryOut: {
            /**
             * Key
             * @enum {string}
             */
            key: "summary.checked" | "summary.no_facts";
            /** Counts */
            counts: {
                [key: string]: number;
            };
        };
        /** Transfer */
        Transfer: {
            /** Prompt */
            prompt: string;
            /** Options */
            options: components["schemas"]["TransferOption"][];
            /** Unknowns */
            unknowns: string[];
        };
        /** TransferOption */
        TransferOption: {
            /** Id */
            id: string;
            /** Text */
            text: string;
        };
        /** ValidationError */
        ValidationError: {
            /** Location */
            loc: (string | number)[];
            /** Message */
            msg: string;
            /** Error Type */
            type: string;
            /** Input */
            input?: unknown;
            /** Context */
            ctx?: Record<string, never>;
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
    health_healthz_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HealthStatus"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    practice_api_practice_post: {
        parameters: {
            query?: never;
            header?: {
                "idempotency-key"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["PracticeRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PracticeResponse"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    list_scenarios_api_scenarios_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ScenariosResponse"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    delete_session_api_session_delete: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    create_review_api_reviews_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ReviewInput"];
            };
        };
        responses: {
            /** @description OK */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Reused"];
                };
            };
            /** @description Successful Response */
            202: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Started"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    recheck_review_api_reviews__report_id__recheck_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                report_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ReviewInput"];
            };
        };
        responses: {
            /** @description Successful Response */
            202: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Started"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    get_review_api_reviews__report_id__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                report_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Running"] | components["schemas"]["Done"] | components["schemas"]["Failed"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    google_start_api_auth_google_start_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            302: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    google_callback_api_auth_google_callback_get: {
        parameters: {
            query?: {
                state?: string | null;
                code?: string | null;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            302: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    sign_out_api_auth_sign_out_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    me_api_me_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["MeResponse"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    delete_me_api_me_delete: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    update_settings_api_me_settings_put: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["SettingsRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SettingsResponse"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
    export_api_me_export_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": unknown;
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorEnvelope"];
                };
            };
        };
    };
}
