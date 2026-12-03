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
    "/api/generated-scenarios": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Generate */
        post: operations["generate_api_generated_scenarios_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/generated-scenarios/{scenario_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Get Generated */
        get: operations["get_generated_api_generated_scenarios__scenario_id__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/events": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** List Events */
        get: operations["list_events_api_events_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/events/{event_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Get Event */
        get: operations["get_event_api_events__event_id__get"];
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
    "/api/lessons": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** List Lessons */
        get: operations["list_lessons_api_lessons_get"];
        put?: never;
        /** Create Lesson */
        post: operations["create_lesson_api_lessons_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/lessons/{lesson_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Get Lesson */
        get: operations["get_lesson_api_lessons__lesson_id__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/quiz-answers": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Answer Quiz */
        post: operations["answer_quiz_api_quiz_answers_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/path": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Path */
        get: operations["path_api_path_get"];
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
        /** AnswerIn */
        AnswerIn: {
            /** Question Id */
            question_id: string;
            /** Option Id */
            option_id: string;
        };
        /** AnswerResult */
        AnswerResult: {
            /** Question Id */
            question_id: string;
            /** Option Id */
            option_id: string;
            /** Correct */
            correct: boolean;
            /** Correct Option Id */
            correct_option_id: string;
            /** Explanation */
            explanation: string;
            /** Correct Explanation */
            correct_explanation: string;
        };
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
        /** BuyOrder */
        BuyOrder: {
            /**
             * Type
             * @enum {string}
             */
            type: "LO" | "ATO";
            /** Price Vnd */
            price_vnd?: number | null;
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
        /** Company */
        Company: {
            /** Name */
            name: string;
            /** Ticker */
            ticker: string;
            exchange: components["schemas"]["Exchange"];
        };
        /** CompanyBase */
        CompanyBase: {
            /** Name */
            name: string;
            /** Ticker */
            ticker: string;
            exchange: components["schemas"]["Exchange"];
        };
        /**
         * Concept
         * @description A concept card's check question; answered in the browser, never graded.
         */
        Concept: {
            /** Id */
            id: string;
            /** Topic Id */
            topic_id: string;
            check: components["schemas"]["QuizQuestion"];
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
        /** @enum {string} */
        EventChoice: "wait" | "decline" | "buy";
        /** EventDetail */
        EventDetail: {
            /** Id */
            id: string;
            /** Title */
            title: string;
            /**
             * Level
             * @enum {string}
             */
            level: "basic" | "advanced";
            /** Topics */
            topics: string[];
            company: components["schemas"]["CompanyBase"];
            /**
             * Decision Date
             * Format: date
             */
            decision_date: string;
            /**
             * Fictional
             * @default false
             */
            fictional: boolean;
            /** Label */
            label?: string | null;
            /** Stage */
            stage?: number | null;
            /** Order */
            order?: number | null;
            form?: components["schemas"]["Form"] | null;
            /** Context */
            context: components["schemas"]["Sentence"][];
            /** Outcome */
            outcome: components["schemas"]["Sentence"][];
            /** Sources */
            sources: components["schemas"]["SourceOut"][];
            prices: components["schemas"]["PricesOut"];
            index?: components["schemas"]["IndexOut"] | null;
            rules: components["schemas"]["RulesOut"];
            fees: components["schemas"]["Fees"];
            budget: components["schemas"]["BudgetRules"];
            /** Reasons */
            reasons: components["schemas"]["Reason"][];
            /** Concepts */
            concepts: components["schemas"]["Concept"][];
        };
        /** EventLessonResponse */
        EventLessonResponse: {
            /** Lesson Id */
            lesson_id: string;
            /** Scenario Id */
            scenario_id: string;
            /** Topic Id */
            topic_id: string;
            /** Sections */
            sections: components["schemas"]["SectionOut"][];
            personal: components["schemas"]["PersonalOut"] | null;
            habit?: components["schemas"]["HabitOutput"] | null;
            lesson_mode: components["schemas"]["LessonMode"];
            fallback_reason: components["schemas"]["app__learning__lesson__FallbackReason"] | null;
            /** Questions */
            questions: components["schemas"]["QuestionOut"][];
            consequences: components["schemas"]["HistoricalOut"];
        };
        /** EventOrder */
        EventOrder: {
            /** Shares */
            shares: number;
            buy: components["schemas"]["BuyOrder"];
            sell?: components["schemas"]["SellOrder"] | null;
        };
        /** EventSummary */
        EventSummary: {
            /** Id */
            id: string;
            /** Title */
            title: string;
            /**
             * Level
             * @enum {string}
             */
            level: "basic" | "advanced";
            /** Topics */
            topics: string[];
            company: components["schemas"]["Company"];
            /**
             * Decision Date
             * Format: date
             */
            decision_date: string;
            /**
             * State
             * @enum {string}
             */
            state: "new" | "done";
        };
        /** EvidenceItem */
        EvidenceItem: {
            /** Label */
            label: string | "generated.evidence_label";
            /** Title */
            title: string;
            /** Text */
            text: string;
            /** Kind */
            kind?: ("primary" | "press") | null;
            /** Published At */
            published_at?: string | null;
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
        /** @enum {string} */
        Exchange: "HOSE" | "HNX" | "UPCOM";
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
        /** Fees */
        Fees: {
            /** Broker Bp */
            broker_bp: number;
            /** Sell Tax Bp */
            sell_tax_bp: number;
        };
        /** Fill */
        Fill: {
            /** Filled */
            filled: boolean;
            /**
             * Date
             * Format: date
             */
            date: string;
            /** Price Vnd */
            price_vnd: number | null;
        };
        /** @enum {string} */
        Form: "watch" | "simple" | "limit" | "full";
        /** GenerateRequest */
        GenerateRequest: {
            /** Topic Id */
            topic_id?: string | null;
            /**
             * Ai Consent
             * @default false
             */
            ai_consent: boolean;
        };
        /** GeneratedOut */
        GeneratedOut: {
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
            /**
             * Generated
             * @default true
             * @constant
             */
            generated: true;
        };
        /** GenerationError */
        GenerationError: {
            /** Code */
            code: string;
            /** Message Key */
            message_key: string;
            /** Reason */
            reason?: string | null;
            /** Request Id */
            request_id?: string | null;
            /** Fallback Topic Id */
            fallback_topic_id: string;
        };
        /** HTTPValidationError */
        HTTPValidationError: {
            /** Detail */
            detail?: components["schemas"]["ValidationError"][];
        };
        /** Habit */
        Habit: {
            /**
             * Id
             * @enum {string}
             */
            id: "buy_after_rise" | "buy_after_fall" | "large_share";
            /** Count */
            count: number;
            /** Window */
            window?: number | null;
            /** Last */
            last?: number | null;
        };
        /** HabitOutput */
        HabitOutput: {
            /**
             * Habit Id
             * @enum {string}
             */
            habit_id: "buy_after_rise" | "buy_after_fall" | "large_share";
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
        /** Historical */
        Historical: {
            buy?: components["schemas"]["Fill"] | null;
            sell?: components["schemas"]["SellResult"] | null;
            /**
             * Buy Fee
             * @default 0
             */
            buy_fee: number;
            /**
             * Sell Fee
             * @default 0
             */
            sell_fee: number;
            /**
             * Sell Tax
             * @default 0
             */
            sell_tax: number;
            /** Cash End */
            cash_end: number;
            /**
             * Profit
             * @default 0
             */
            profit: number;
            /**
             * Profit Pct
             * @default 0
             */
            profit_pct: number;
            /** Index Change Pct */
            index_change_pct?: number | null;
        };
        /** HistoricalOut */
        HistoricalOut: {
            historical: components["schemas"]["Historical"];
        };
        /** IndexClose */
        IndexClose: {
            /**
             * Date
             * Format: date
             */
            date: string;
            /** Close */
            close: number;
        };
        /** IndexOut */
        IndexOut: {
            /** Name */
            name: string;
            /** Closes */
            closes: components["schemas"]["IndexClose"][];
            /** Source Url */
            source_url?: string | null;
        };
        /** @enum {string} */
        LessonMode: "ai" | "authored";
        /** LessonRequest */
        LessonRequest: {
            /** Scenario Id */
            scenario_id: string;
            /** Choice */
            choice: ("wait" | "decline" | "allocate") | components["schemas"]["EventChoice"];
            /** Virtual Budget Vnd */
            virtual_budget_vnd: number;
            /** Allocation Vnd */
            allocation_vnd?: number | null;
            order?: components["schemas"]["EventOrder"] | null;
            reason?: components["schemas"]["ReasonIn"] | null;
            /**
             * Ai Consent
             * @default false
             */
            ai_consent: boolean;
        };
        /** LessonResponse */
        LessonResponse: {
            /** Lesson Id */
            lesson_id: string;
            /** Scenario Id */
            scenario_id: string;
            /** Topic Id */
            topic_id: string;
            /** Sections */
            sections: components["schemas"]["SectionOut"][];
            personal: components["schemas"]["PersonalOut"] | null;
            habit?: components["schemas"]["HabitOutput"] | null;
            lesson_mode: components["schemas"]["LessonMode"];
            fallback_reason: components["schemas"]["app__learning__lesson__FallbackReason"] | null;
            /** Questions */
            questions: components["schemas"]["QuestionOut"][];
        };
        /** LessonSummary */
        LessonSummary: {
            /** Id */
            id: string;
            /** Scenario Id */
            scenario_id: string;
            /** Title */
            title: string;
            /** Created At */
            created_at: string;
        };
        /** LessonsResponse */
        LessonsResponse: {
            /** Lessons */
            lessons: components["schemas"]["LessonSummary"][];
        };
        /** @enum {string} */
        Level: "new" | "learning" | "understood";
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
        /** Mark */
        Mark: {
            /**
             * Date
             * Format: date
             */
            date: string;
            /** Price Vnd */
            price_vnd: number;
        };
        /** MeResponse */
        MeResponse: {
            /** Signed In */
            signed_in: boolean;
            /** Signin Available */
            signin_available: boolean;
            retention: components["schemas"]["Retention"];
            /** Store Reasons */
            store_reasons?: boolean | null;
            /** Store Reasons Answered */
            store_reasons_answered?: boolean | null;
            /** Created At */
            created_at?: string | null;
        };
        /** Option */
        Option: {
            /** Id */
            id: string;
            /** Text */
            text: string;
            /** Correct */
            correct: boolean;
            /** Explanation */
            explanation: string;
        };
        /** OptionOut */
        OptionOut: {
            /** Id */
            id: string;
            /** Text */
            text: string;
        };
        /** @enum {string} */
        OrderLevel: "simple" | "limit" | "full";
        /** OutcomeOut */
        OutcomeOut: {
            /** Return */
            return: number;
            /** Allocated Vnd */
            allocated_vnd: number;
            /** Total Vnd */
            total_vnd: number;
        };
        /** PathLesson */
        PathLesson: {
            /** Id */
            id: string;
            /**
             * Kind
             * @default scenario
             * @enum {string}
             */
            kind: "scenario" | "event";
            /** Stage */
            stage: number;
            /** Order */
            order: number;
            /** Title */
            title: string;
            /** Topic Id */
            topic_id: string;
            /**
             * State
             * @enum {string}
             */
            state: "new" | "done";
        };
        /** PathResponse */
        PathResponse: {
            order_level: components["schemas"]["OrderLevel"];
            /** Habits */
            habits: components["schemas"]["Habit"][];
            /** Generated */
            generated: components["schemas"]["PathLesson"][];
            /** Lessons */
            lessons: components["schemas"]["PathLesson"][];
            /** Events */
            events: components["schemas"]["EventSummary"][];
            /** Topics */
            topics: components["schemas"]["PathTopic"][];
            suggestion: components["schemas"]["SuggestionOut"] | null;
        };
        /** PathTopic */
        PathTopic: {
            /** Id */
            id: string;
            /** Title */
            title: string;
            mastery: components["schemas"]["Level"];
        };
        /** PersonalOut */
        PersonalOut: {
            /** Span */
            span: string | null;
            /** Text */
            text: string;
        };
        /** PracticeRequest */
        PracticeRequest: {
            /** Scenario Id */
            scenario_id: string;
            /** Choice */
            choice: ("wait" | "decline" | "allocate") | components["schemas"]["EventChoice"];
            /** Virtual Budget Vnd */
            virtual_budget_vnd: number;
            /** Allocation Vnd */
            allocation_vnd?: number | null;
            order?: components["schemas"]["EventOrder"] | null;
            reason?: components["schemas"]["ReasonIn"] | null;
            /**
             * Ai Consent
             * @default false
             */
            ai_consent: boolean;
        };
        /** PracticeResponse */
        PracticeResponse: {
            /** Consequences */
            consequences: components["schemas"]["ConsequencesOut"] | components["schemas"]["HistoricalOut"];
            reflection: components["schemas"]["ReflectionOut"] | null;
            reflection_mode: components["schemas"]["ReflectionMode"];
            fallback_reason: components["schemas"]["app__practice__reflect__FallbackReason"] | null;
        };
        /**
         * PricesOut
         * @description ``source`` fields are absent for a fictional, authored series.
         */
        PricesOut: {
            window: components["schemas"]["Window"];
            /** Sessions */
            sessions: components["schemas"]["SessionPrices"][];
            /** Source */
            source?: string | null;
            /** Source Url */
            source_url?: string | null;
            /** Retrieved At */
            retrieved_at?: string | null;
        };
        /** QuestionOut */
        QuestionOut: {
            /** Id */
            id: string;
            /** Topic Id */
            topic_id: string;
            /** Text */
            text: string;
            /** Options */
            options: components["schemas"]["OptionOut"][];
        };
        /** QuizQuestion */
        QuizQuestion: {
            /** Id */
            id: string;
            /** Text */
            text: string;
            /** Options */
            options: components["schemas"]["Option"][];
        };
        /** QuizRequest */
        QuizRequest: {
            /** Lesson Id */
            lesson_id: string;
            /** Answers */
            answers: components["schemas"]["AnswerIn"][];
        };
        /** QuizResponse */
        QuizResponse: {
            /** Results */
            results: components["schemas"]["AnswerResult"][];
            /** Mastery */
            mastery: {
                [key: string]: components["schemas"]["Level"];
            };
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
        /**
         * Retention
         * @description How long sign-in data is kept, for the sign-in notice (F8).
         */
        Retention: {
            /** Signed In Session Days */
            signed_in_session_days: number;
            /** Inactive Account Days */
            inactive_account_days: number;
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
        /** RulesOut */
        RulesOut: {
            /** Lot */
            lot: number;
            /** Ticks */
            ticks: components["schemas"]["Tick"][];
            /** Settlement Sessions */
            settlement_sessions: number;
            /** Source */
            source?: string | null;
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
        /** SavedLesson */
        SavedLesson: {
            /** Lesson Id */
            lesson_id: string;
            /** Scenario Id */
            scenario_id: string;
            /** Topic Id */
            topic_id: string;
            /** Sections */
            sections: components["schemas"]["SectionOut"][];
            personal: components["schemas"]["PersonalOut"] | null;
            habit?: components["schemas"]["HabitOutput"] | null;
            lesson_mode: components["schemas"]["LessonMode"];
            fallback_reason: components["schemas"]["app__learning__lesson__FallbackReason"] | null;
            /** Questions */
            questions: components["schemas"]["QuestionOut"][];
            /** Created At */
            created_at: string;
            /** Answers */
            answers: components["schemas"]["AnswerResult"][];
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
        /** SectionOut */
        SectionOut: {
            /** Heading */
            heading: string;
            /** Body */
            body: string;
            /** Key Point Ids */
            key_point_ids: string[];
        };
        /** SellOrder */
        SellOrder: {
            /**
             * Date
             * Format: date
             */
            date: string;
            /**
             * Type
             * @enum {string}
             */
            type: "LO" | "ATC";
            /** Price Vnd */
            price_vnd?: number | null;
        };
        /** SellResult */
        SellResult: {
            /** Filled */
            filled: boolean;
            /** Date */
            date: string | null;
            /** Price Vnd */
            price_vnd: number | null;
            estimate: components["schemas"]["Mark"] | null;
        };
        /** Sentence */
        Sentence: {
            /** Text */
            text: string;
            /** Sources */
            sources: string[];
        };
        /** SessionPrices */
        SessionPrices: {
            /**
             * Date
             * Format: date
             */
            date: string;
            /** Reference */
            reference: number;
            /** Ceiling */
            ceiling: number;
            /** Floor */
            floor: number;
            /** Open */
            open: number;
            /** High */
            high: number;
            /** Low */
            low: number;
            /** Close */
            close: number;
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
        /**
         * SourceOut
         * @description A cited source. A fictional one has no ``url`` and no ``retrieved_at``.
         */
        SourceOut: {
            /** Id */
            id: string;
            /** Publisher */
            publisher: string;
            /**
             * Kind
             * @enum {string}
             */
            kind: "primary" | "press";
            /** Published At */
            published_at: string | null;
            /** Published At Note */
            published_at_note?: string | null;
            /** Excerpt */
            excerpt: string;
            /** Url */
            url?: string | null;
            /** Retrieved At */
            retrieved_at?: string | null;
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
        /** SuggestionOut */
        SuggestionOut: {
            /**
             * Kind
             * @enum {string}
             */
            kind: "lesson" | "event" | "generated" | "review";
            /** Id */
            id: string;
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
        /** Tick */
        Tick: {
            /** From Vnd */
            from_vnd: number;
            /** Tick Vnd */
            tick_vnd: number;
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
        /** Unavailable */
        Unavailable: {
            error: components["schemas"]["GenerationError"];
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
        /** Window */
        Window: {
            /** Before */
            before: number;
            /** After */
            after: number;
        };
        /** @enum {string} */
        app__learning__lesson__FallbackReason: "no_consent" | "ai_unavailable" | "invalid_output";
        /** @enum {string} */
        app__practice__reflect__FallbackReason: "preset_reason" | "no_consent" | "ai_unavailable" | "invalid_output";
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
    generate_api_generated_scenarios_post: {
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
                "application/json": components["schemas"]["GenerateRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["GeneratedOut"];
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
            /** @description Service Unavailable */
            503: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Unavailable"];
                };
            };
        };
    };
    get_generated_api_generated_scenarios__scenario_id__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                scenario_id: string;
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
                    "application/json": components["schemas"]["GeneratedOut"];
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
    list_events_api_events_get: {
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
                    "application/json": components["schemas"]["EventSummary"][];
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
    get_event_api_events__event_id__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                event_id: string;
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
                    "application/json": components["schemas"]["EventDetail"];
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
    list_lessons_api_lessons_get: {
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
                    "application/json": components["schemas"]["LessonsResponse"];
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
    create_lesson_api_lessons_post: {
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
                "application/json": components["schemas"]["LessonRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["EventLessonResponse"] | components["schemas"]["LessonResponse"];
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
    get_lesson_api_lessons__lesson_id__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                lesson_id: string;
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
                    "application/json": components["schemas"]["SavedLesson"];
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
    answer_quiz_api_quiz_answers_post: {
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
                "application/json": components["schemas"]["QuizRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["QuizResponse"];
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
    path_api_path_get: {
        parameters: {
            query?: {
                ai_consent?: boolean;
            };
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
                    "application/json": components["schemas"]["PathResponse"];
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
}
