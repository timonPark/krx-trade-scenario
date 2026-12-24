// 이 파일은 `npm run gen:api` 가 백엔드의 OpenAPI 문서에서 만든다. 손으로 고치지 않는다.

export interface paths {
    "/api/account/buying-power": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Read Buying Power
         * @description 틀린 비밀번호는 403 (잠금 횟수에 센다), 잠김 423, 키 없음 409, 토스 실패는 422·502.
         */
        post: operations["read_buying_power_api_account_buying_power_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/auth/login": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Login */
        post: operations["login_api_auth_login_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/auth/logout": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Logout */
        post: operations["logout_api_auth_logout_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/auth/me": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Me */
        get: operations["me_api_auth_me_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/connection": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Read Connection */
        get: operations["read_connection_api_connection_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/connection/ip-check": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Check Ip */
        post: operations["check_ip_api_connection_ip_check_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/connection/telegram": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /**
         * Save Telegram
         * @description 시험 메시지가 전송되면 저장한다. 실패하면 전에 저장한 값을 그대로 둔다.
         */
        put: operations["save_telegram_api_connection_telegram_put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/connection/toss": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /**
         * Save Toss
         * @description 고른 계좌가 토스의 목록에 있으면 키를 암호화해 저장하고, 세션들의 메모리 키도 바꾼다.
         */
        put: operations["save_toss_api_connection_toss_put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/connection/toss/accounts": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Read Toss Accounts
         * @description 그 키로 고를 수 있는 계좌를 보여 준다. 아무것도 저장하지 않는다.
         */
        post: operations["read_toss_accounts_api_connection_toss_accounts_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/health": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Health */
        get: operations["health_api_health_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/stocks/{stock_code}/daily": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Read Stock Daily */
        get: operations["read_stock_daily_api_stocks__stock_code__daily_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/stocks/{stock_code}/dart": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Read Stock Dart */
        get: operations["read_stock_dart_api_stocks__stock_code__dart_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/stocks/{stock_code}/flows": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Read Stock Flows */
        get: operations["read_stock_flows_api_stocks__stock_code__flows_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/stocks/{stock_code}/name": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Read Stock Name */
        get: operations["read_stock_name_api_stocks__stock_code__name_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/stocks/{stock_code}/price": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Read Stock Price */
        get: operations["read_stock_price_api_stocks__stock_code__price_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/strategy-requests": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Ask Strategy
         * @description 요청을 저장하고 바로 답한다. 판정은 차례가 오면 뒤에서 돈다.
         */
        post: operations["ask_strategy_api_strategy_requests_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/strategy-requests/latest": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Read Latest Strategy Request
         * @description 화면을 다시 열었을 때 이어서 보일, 가장 최근 요청. 요청한 적이 없으면 null.
         */
        get: operations["read_latest_strategy_request_api_strategy_requests_latest_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/strategy-requests/ready": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Check Ready
         * @description 요청하기 전에 화면이 부른다. 토스 키가 없거나 다시 로그인해야 하면 409.
         */
        get: operations["check_ready_api_strategy_requests_ready_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/strategy-requests/{request_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Read Strategy Request
         * @description 다른 계정의 요청도 없는 요청과 똑같이 404 다.
         */
        get: operations["read_strategy_request_api_strategy_requests__request_id__get"];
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
        /**
         * BuyingPower
         * @description 현금 매수 가능 금액(원)과 토스에서 읽은 시각.
         */
        BuyingPower: {
            /** Amount */
            amount: number;
            /**
             * Checked At
             * Format: date-time
             */
            checked_at: string;
        };
        /**
         * BuyingPowerRequest
         * @description 금액을 볼 때마다 다시 넣는 현재 비밀번호.
         */
        BuyingPowerRequest: {
            /** Password */
            password: string;
        };
        /**
         * Connection
         * @description 연결 설정 화면이 보여 주는 세 가지 상태.
         */
        Connection: {
            ip: components["schemas"]["IpStatus"];
            telegram: components["schemas"]["TelegramStatus"];
            toss: components["schemas"]["TossStatus"];
        };
        /**
         * DailyCandle
         * @description 끝난 일봉 하나 (한국거래소와 넥스트레이드를 합친 값). 거래대금은 토스가 주지 않는다.
         */
        DailyCandle: {
            /** Close */
            close: number;
            /**
             * Day
             * Format: date
             */
            day: string;
            /** High */
            high: number;
            /** Low */
            low: number;
            /** Open */
            open: number;
            /** Volume */
            volume: number;
        };
        /**
         * DailyFlow
         * @description 하루의 외국인·기관 순매수. 한국거래소만의 수량(주)이고, 매수 우위면 양수다.
         */
        DailyFlow: {
            /**
             * Date
             * Format: date
             */
            date: string;
            /** Foreign Net */
            foreign_net: number;
            /** Institution Net */
            institution_net: number;
        };
        /** Disclosure */
        Disclosure: {
            /**
             * Date
             * Format: date
             */
            date: string;
            /** Kind */
            kind: string;
            /** Largest Holder Change */
            largest_holder_change: boolean;
            /** Title */
            title: string;
        };
        /** HTTPValidationError */
        HTTPValidationError: {
            /** Detail */
            detail?: components["schemas"]["ValidationError"][];
        };
        /**
         * Health
         * @description 서버가 살아 있는지와 시험 모드인지.
         */
        Health: {
            /** Dry Run */
            dry_run: boolean;
            /** Status */
            status: string;
        };
        /**
         * Indicators
         * @description 끝난 일봉으로 계산한 지표. 계산할 수 없으면 null. RSI·ATR 은 Wilder 방식.
         */
        Indicators: {
            /** Atr14 */
            atr14: number | null;
            /** Avg Trading Value 20 */
            avg_trading_value_20: number | null;
            /** Ma120 */
            ma120: number | null;
            /** Ma20 */
            ma20: number | null;
            /** Ma5 */
            ma5: number | null;
            /** Ma60 */
            ma60: number | null;
            /** Rsi14 */
            rsi14: number | null;
        };
        /**
         * IpCheckAnswer
         * @description 방금 한 확인의 결과. 공인 IP 를 알아내지 못했으면 address 만 null 이다.
         */
        IpCheckAnswer: {
            /** Address */
            address: string | null;
            /** Allowed */
            allowed: boolean;
            /**
             * Checked At
             * Format: date-time
             */
            checked_at: string;
        };
        /** IpCheckRequest */
        IpCheckRequest: {
            /** Password */
            password: string;
        };
        /** IpStatus */
        IpStatus: {
            /** Address */
            address: string | null;
            /** Allowed */
            allowed: boolean | null;
            /** Checked At */
            checked_at: string | null;
        };
        /**
         * JudgedLine
         * @description 작성 불가 표의 한 줄: 항목, 결과, 값. 자료를 받지 못했으면 missing_reason 이 있다.
         */
        JudgedLine: {
            /**
             * Item
             * @enum {string}
             */
            item: "stock_code" | "daily_count";
            /** Missing Reason */
            missing_reason: ("invalid_key" | "ip_not_allowed" | "no_account" | "stock_not_found" | "unreachable") | ("no_dart_key" | "dart_unreachable" | "dart_key_refused" | "dart_limit" | "dart_failed") | ("naver_unreachable" | "naver_failed" | "naver_changed" | "naver_no_data") | ("too_few_candles" | "no_report" | "not_in_dart" | "not_in_report" | "no_previous_report") | null;
            /**
             * Result
             * @enum {string}
             */
            result: "passed" | "failed" | "missing" | "not_checked";
            /** Value */
            value: string | null;
        };
        /**
         * Locked
         * @description 잠긴 계정의 423 본문. reason 은 늘 "locked" 다.
         */
        Locked: {
            /**
             * Reason
             * @constant
             */
            reason: "locked";
            /** Retry After Seconds */
            retry_after_seconds: number;
        };
        /** LoggedInAccount */
        LoggedInAccount: {
            /** Id */
            id: number;
            /** Login Id */
            login_id: string;
            /**
             * Role
             * @enum {string}
             */
            role: "user" | "admin";
        };
        /** LoginRequest */
        LoginRequest: {
            /** Login Id */
            login_id: string;
            /** Password */
            password: string;
        };
        /**
         * MissingItem
         * @description 받지 못한 항목과 이유 (collect/missing.py).
         */
        MissingItem: {
            /** Item */
            item: string;
            /** Reason */
            reason: ("invalid_key" | "ip_not_allowed" | "no_account" | "stock_not_found" | "unreachable") | ("no_dart_key" | "dart_unreachable" | "dart_key_refused" | "dart_limit" | "dart_failed") | ("naver_unreachable" | "naver_failed" | "naver_changed" | "naver_no_data") | ("too_few_candles" | "no_report" | "not_in_dart" | "not_in_report" | "no_previous_report");
        };
        /** QuarterFinancials */
        QuarterFinancials: {
            net_income: components["schemas"]["WonAmount"];
            operating_cash_flow: components["schemas"]["WonAmount"];
            operating_income: components["schemas"]["WonAmount"];
            operating_margin: components["schemas"]["Ratio"];
            /**
             * Period
             * @enum {string}
             */
            period: "latest" | "previous" | "year_ago";
            /** Quarter */
            quarter: string;
            receivables: components["schemas"]["WonAmount"];
            /** Receivables Include Others */
            receivables_include_others: boolean;
            revenue: components["schemas"]["WonAmount"];
        };
        /**
         * Ratio
         * @description 백분율(%), 소수 둘째 자리.
         */
        Ratio: {
            /** Cumulative */
            cumulative: number | null;
            /** Standalone */
            standalone: number | null;
        };
        /**
         * Readiness
         * @description 전략을 요청할 수 있는가. 할 수 없으면 이 응답 대신 409 와 이유가 온다.
         */
        Readiness: {
            /** Ready */
            ready: boolean;
        };
        /**
         * Refusal
         * @description 실패한 요청의 본문. reason 으로 화면이 안내 문구를 고른다.
         */
        Refusal: {
            /** Reason */
            reason: ("not_logged_in" | "suspended" | "wrong_credentials" | "unknown_account" | "wrong_password" | "no_toss_key" | "toss_key_locked" | "unreachable" | "invalid_request" | "request_not_found") | ("invalid_key" | "ip_not_allowed" | "no_account" | "stock_not_found" | "unreachable") | ("invalid_token" | "chat_not_found" | "unreachable") | ("no_dart_key" | "dart_unreachable" | "dart_key_refused" | "dart_limit" | "dart_failed") | ("naver_unreachable" | "naver_failed" | "naver_changed" | "naver_no_data");
        };
        /** StockDailyData */
        StockDailyData: {
            /** Daily */
            daily: components["schemas"]["DailyCandle"][];
            indicators: components["schemas"]["Indicators"];
            /** Missing */
            missing: components["schemas"]["MissingItem"][];
        };
        /** StockDartData */
        StockDartData: {
            /** Disclosures */
            disclosures: components["schemas"]["Disclosure"][];
            /** Financials */
            financials: components["schemas"]["QuarterFinancials"][];
            /** Missing */
            missing: components["schemas"]["MissingItem"][];
        };
        /** StockFlowData */
        StockFlowData: {
            /** Flows */
            flows: components["schemas"]["DailyFlow"][];
            /** Missing */
            missing: components["schemas"]["MissingItem"][];
        };
        /**
         * StockName
         * @description 토스증권의 종목 이름. 우선주도 자기 이름이다.
         */
        StockName: {
            /** Missing */
            missing: components["schemas"]["MissingItem"][];
            /** Name */
            name: string | null;
        };
        /**
         * StockPrice
         * @description 현재가(원)와 토스가 그 값을 낸 시각.
         */
        StockPrice: {
            /**
             * At
             * Format: date-time
             */
            at: string;
            /** Price */
            price: number;
        };
        /** StockPriceData */
        StockPriceData: {
            /** Missing */
            missing: components["schemas"]["MissingItem"][];
            price: components["schemas"]["StockPrice"] | null;
        };
        /** StrategyAsk */
        StrategyAsk: {
            /** Stock Code */
            stock_code: string;
        };
        /**
         * StrategyRequest
         * @description 전략 요청 하나. stage 는 판정중일 때만, reason 과 decided_at 은 판정이 끝났을 때만 있다.
         *
         *     stage 의 waiting_turn 은 앞 요청의 판정을 기다리는 차례 대기, waiting_next 는 다음 단계 대기다.
         *     stock_name 은 토스에서 받지 못했거나 없는 종목이면 비어 있다. stock_themes 는 네이버
         *     증권의 테마이고, 받지 못했으면 null, 어느 테마에도 없으면 빈 목록이다. 둘 다 판정을 시작할 때
         *     받으므로, 판정이 도는 동안의 null 은 아직 받지 않은 것일 수 있다.
         */
        StrategyRequest: {
            /** Decided At */
            decided_at: string | null;
            /** Id */
            id: number;
            /** Lines */
            lines: components["schemas"]["JudgedLine"][];
            /** Reason */
            reason: ("stock_not_found" | "few_trading_days" | "no_data" | "writing_failed") | null;
            /**
             * Requested At
             * Format: date-time
             */
            requested_at: string;
            /** Stage */
            stage: ("stock_code" | "daily_count") | ("waiting_turn" | "waiting_next") | null;
            /**
             * Status
             * @enum {string}
             */
            status: "judging" | "rejected" | "written";
            /** Stock Code */
            stock_code: string;
            /** Stock Name */
            stock_name: string | null;
            /** Stock Themes */
            stock_themes: string[] | null;
        };
        /** TelegramSetting */
        TelegramSetting: {
            /** Bot Token */
            bot_token: string;
            /** Chat Id */
            chat_id: string;
        };
        /** TelegramStatus */
        TelegramStatus: {
            /** Connected */
            connected: boolean;
        };
        /**
         * TossAccountOption
         * @description 고를 수 있는 계좌. account_ref 로 그 계좌를 다시 가리킨다.
         */
        TossAccountOption: {
            /** Account Ref */
            account_ref: string;
            /** Brokerage Account */
            brokerage_account: string;
            /** Kind */
            kind: string;
        };
        /** TossAccountOptions */
        TossAccountOptions: {
            /** Accounts */
            accounts: components["schemas"]["TossAccountOption"][];
        };
        /** TossKeyChoice */
        TossKeyChoice: {
            /** Account Ref */
            account_ref: string;
            /** Client Id */
            client_id: string;
            /** Client Secret */
            client_secret: string;
            /** Password */
            password: string;
        };
        /**
         * TossKeyInput
         * @description 토스 키와, 그 키를 암호화할 현재 비밀번호.
         */
        TossKeyInput: {
            /** Client Id */
            client_id: string;
            /** Client Secret */
            client_secret: string;
            /** Password */
            password: string;
        };
        /** TossStatus */
        TossStatus: {
            /** Brokerage Account */
            brokerage_account: string | null;
            /** Connected */
            connected: boolean;
        };
        /** ValidationError */
        ValidationError: {
            /** Context */
            ctx?: Record<string, never>;
            /** Input */
            input?: unknown;
            /** Location */
            loc: (string | number)[];
            /** Message */
            msg: string;
            /** Error Type */
            type: string;
        };
        /**
         * WonAmount
         * @description 원 단위. standalone 은 그 분기 3개월, cumulative 는 그해 1월부터.
         *
         *     매출채권은 둘 다 분기말 잔액이다.
         */
        WonAmount: {
            /** Cumulative */
            cumulative: number | null;
            /** Standalone */
            standalone: number | null;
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
    read_buying_power_api_account_buying_power_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: {
                krx_session?: string | null;
            };
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["BuyingPowerRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["BuyingPower"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Refusal"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Refusal"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Refusal"];
                };
            };
            /** @description Unprocessable Content */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Refusal"];
                };
            };
            /** @description Locked */
            423: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Locked"];
                };
            };
            /** @description Bad Gateway */
            502: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Refusal"];
                };
            };
        };
    };
    login_api_auth_login_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["LoginRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["LoggedInAccount"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Refusal"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Refusal"];
                };
            };
            /** @description Unprocessable Content */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Refusal"];
                };
            };
            /** @description Locked */
            423: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Locked"];
                };
            };
        };
    };
    logout_api_auth_logout_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: {
                krx_session?: string | null;
            };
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
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    me_api_auth_me_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: {
                krx_session?: string | null;
            };
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["LoggedInAccount"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Refusal"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Refusal"];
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
        };
    };
    read_connection_api_connection_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: {
                krx_session?: string | null;
            };
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Connection"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Refusal"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Refusal"];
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
        };
    };
    check_ip_api_connection_ip_check_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: {
                krx_session?: string | null;
            };
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["IpCheckRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["IpCheckAnswer"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Refusal"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Refusal"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Refusal"];
                };
            };
            /** @description Unprocessable Content */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Refusal"];
                };
            };
            /** @description Locked */
            423: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Locked"];
                };
            };
            /** @description Bad Gateway */
            502: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Refusal"];
                };
            };
        };
    };
    save_telegram_api_connection_telegram_put: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: {
                krx_session?: string | null;
            };
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["TelegramSetting"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["TelegramStatus"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Refusal"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Refusal"];
                };
            };
            /** @description Unprocessable Content */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Refusal"];
                };
            };
            /** @description Bad Gateway */
            502: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Refusal"];
                };
            };
        };
    };
    save_toss_api_connection_toss_put: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: {
                krx_session?: string | null;
            };
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["TossKeyChoice"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["TossStatus"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Refusal"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Refusal"];
                };
            };
            /** @description Unprocessable Content */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Refusal"];
                };
            };
            /** @description Locked */
            423: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Locked"];
                };
            };
            /** @description Bad Gateway */
            502: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Refusal"];
                };
            };
        };
    };
    read_toss_accounts_api_connection_toss_accounts_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: {
                krx_session?: string | null;
            };
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["TossKeyInput"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["TossAccountOptions"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Refusal"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Refusal"];
                };
            };
            /** @description Unprocessable Content */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Refusal"];
                };
            };
            /** @description Locked */
            423: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Locked"];
                };
            };
            /** @description Bad Gateway */
            502: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Refusal"];
                };
            };
        };
    };
    health_api_health_get: {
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
                    "application/json": components["schemas"]["Health"];
                };
            };
        };
    };
    read_stock_daily_api_stocks__stock_code__daily_get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                stock_code: string;
            };
            cookie?: {
                krx_session?: string | null;
            };
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["StockDailyData"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Refusal"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Refusal"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Refusal"];
                };
            };
            /** @description Unprocessable Content */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Refusal"];
                };
            };
        };
    };
    read_stock_dart_api_stocks__stock_code__dart_get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                stock_code: string;
            };
            cookie?: {
                krx_session?: string | null;
            };
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["StockDartData"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Refusal"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Refusal"];
                };
            };
            /** @description Unprocessable Content */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Refusal"];
                };
            };
        };
    };
    read_stock_flows_api_stocks__stock_code__flows_get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                stock_code: string;
            };
            cookie?: {
                krx_session?: string | null;
            };
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["StockFlowData"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Refusal"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Refusal"];
                };
            };
            /** @description Unprocessable Content */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Refusal"];
                };
            };
        };
    };
    read_stock_name_api_stocks__stock_code__name_get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                stock_code: string;
            };
            cookie?: {
                krx_session?: string | null;
            };
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["StockName"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Refusal"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Refusal"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Refusal"];
                };
            };
            /** @description Unprocessable Content */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Refusal"];
                };
            };
        };
    };
    read_stock_price_api_stocks__stock_code__price_get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                stock_code: string;
            };
            cookie?: {
                krx_session?: string | null;
            };
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["StockPriceData"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Refusal"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Refusal"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Refusal"];
                };
            };
            /** @description Unprocessable Content */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Refusal"];
                };
            };
        };
    };
    ask_strategy_api_strategy_requests_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: {
                krx_session?: string | null;
            };
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["StrategyAsk"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["StrategyRequest"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Refusal"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Refusal"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Refusal"];
                };
            };
            /** @description Unprocessable Content */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Refusal"];
                };
            };
        };
    };
    read_latest_strategy_request_api_strategy_requests_latest_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: {
                krx_session?: string | null;
            };
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["StrategyRequest"] | null;
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Refusal"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Refusal"];
                };
            };
            /** @description Unprocessable Content */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Refusal"];
                };
            };
        };
    };
    check_ready_api_strategy_requests_ready_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: {
                krx_session?: string | null;
            };
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Readiness"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Refusal"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Refusal"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Refusal"];
                };
            };
            /** @description Unprocessable Content */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Refusal"];
                };
            };
        };
    };
    read_strategy_request_api_strategy_requests__request_id__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                request_id: number;
            };
            cookie?: {
                krx_session?: string | null;
            };
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["StrategyRequest"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Refusal"];
                };
            };
            /** @description Forbidden */
            403: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Refusal"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Refusal"];
                };
            };
            /** @description Unprocessable Content */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Refusal"];
                };
            };
        };
    };
}
