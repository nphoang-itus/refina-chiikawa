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
        /** Reason */
        Reason: {
            /** Id */
            id: string;
            /** Text */
            text: string;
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
