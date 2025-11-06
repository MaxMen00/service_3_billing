-- Основные лимиты пользователя
CREATE TABLE IF NOT EXISTS user_limits (
    user_id UUID PRIMARY KEY,
    base_limit INTEGER NOT NULL DEFAULT 0,
    current_usage INTEGER NOT NULL DEFAULT 0,
    -- Подтвержденные аренды
    total_reserved INTEGER NOT NULL DEFAULT 0,
    -- Активные резервирования
    version INTEGER NOT NULL DEFAULT 1,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);
-- Временные лимиты
CREATE TABLE IF NOT EXISTS temporary_limits (
    id UUID PRIMARY KEY,
    user_id UUID NOT NULL REFERENCES user_limits(user_id),
    additional_limit INTEGER NOT NULL,
    expires_at TIMESTAMPTZ NOT NULL,
    granted_by UUID NOT NULL,
    -- Admin user_id
    reason TEXT,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);
-- Резервирования слотов
CREATE TABLE IF NOT EXISTS reservations (
    id UUID PRIMARY KEY,
    user_id UUID NOT NULL REFERENCES user_limits(user_id),
    vm_id UUID NOT NULL UNIQUE,
    -- Ссылка на VM
    slots INTEGER NOT NULL,
    reserved_at TIMESTAMPTZ NOT NULL,
    expires_at TIMESTAMPTZ NOT NULL
);
-- Аренды
CREATE TABLE IF NOT EXISTS rentals (
    id UUID PRIMARY KEY,
    user_id UUID NOT NULL REFERENCES user_limits(user_id),
    vm_id UUID NOT NULL UNIQUE,
    slots INTEGER NOT NULL,
    -- Количество используемых слотов
    cost_per_hour FLOAT NOT NULL,
    -- {cpu: 2, ram_gb: 4, disk_gb: 50, cost_per_hour: 0.05}
    status TEXT NOT NULL,
    -- 'active', 'completed', 'cancelled', 'failed'
    start_time TIMESTAMPTZ NOT NULL,
    end_time TIMESTAMPTZ -- created_at TIMESTAMPTZ DEFAULT NOW()
);
-- Индексы для производительности
CREATE INDEX idx_reservations_user_id ON reservations(user_id);
CREATE INDEX idx_reservations_expires_at ON reservations(expires_at);
CREATE INDEX idx_temporary_limits_user_id ON temporary_limits(user_id);
CREATE INDEX idx_temporary_limits_expires_at ON temporary_limits(expires_at);
CREATE INDEX idx_rentals_user_id ON rentals(user_id);
CREATE INDEX idx_rentals_status ON rentals(status);