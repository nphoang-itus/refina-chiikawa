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
        /** @enum {string} */
        FallbackReason: "no_consent" | "ai_unavailable" | "invalid_output";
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
        /** ReturnsOut */
        ReturnsOut: {
            /** Favourable Bp */
            favourable_bp: number;
            /** Adverse Bp */
            adverse_bp: number;
        };
        /** ScenarioOut */
        ScenarioOut: {
            /** Id */
            id: string;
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
            transfer: components["schemas"]["Transfer"];
        };
        /** ScenariosResponse */
        ScenariosResponse: {
            /** Scenarios */
            scenarios: components["schemas"]["ScenarioOut"][];
            budget: components["schemas"]["BudgetRules"];
            client: components["schemas"]["ClientRules"];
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
}
