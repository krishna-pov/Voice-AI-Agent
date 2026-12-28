CREATE TABLE IF NOT EXISTS customers (
    customer_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    phone VARCHAR(20) NOT NULL,
    address TEXT NOT NULL,
    do_not_call BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE IF NOT EXISTS technicians (
    technician_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name VARCHAR(100) NOT NULL
);

CREATE TABLE IF NOT EXISTS visits (
    visit_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    customer_id INTEGER NOT NULL REFERENCES customers(customer_id),
    technician_id INTEGER NOT NULL REFERENCES technicians(technician_id),
    visit_date DATE NOT NULL,
    time_slot TIME NOT NULL,
    preferred_slot TIME,
    appliance VARCHAR(100) NOT NULL,
    status VARCHAR(30) NOT NULL DEFAULT 'pending',

    CHECK (status IN (
        'pending',
        'confirmed',
        'cancelled',
        'reschedule',
        'no_answer',
        'human_review'
    )),

    CHECK (time_slot IN ('09:00', '11:00', '14:00', '16:00')),

    CHECK (preferred_slot IN ('09:00', '11:00', '14:00', '16:00')),

    UNIQUE (technician_id, visit_date, time_slot)
);

CREATE TABLE IF NOT EXISTS waiting_list (
    waitlist_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    customer_id INTEGER NOT NULL REFERENCES customers(customer_id),
    appliance VARCHAR(100) NOT NULL,
    requested_date DATE NOT NULL,
    preferred_slot TIME,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    status VARCHAR(30) NOT NULL DEFAULT 'waiting',

    CHECK (status IN ('waiting', 'allocated')),

    CHECK (preferred_slot IN ('09:00', '11:00', '14:00', '16:00'))
);

CREATE TABLE IF NOT EXISTS call_responses (
    response_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    visit_id INTEGER NOT NULL REFERENCES visits(visit_id),
    raw_response TEXT,
    call_status VARCHAR(30) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CHECK (call_status IN (
        'confirmed',
        'cancelled',
        'reschedule',
        'no_answer',
        'invalid_input',
        'do_not_call'
    ))
);

CREATE TABLE IF NOT EXISTS final_schedule (
    schedule_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    customer_id INTEGER NOT NULL REFERENCES customers(customer_id),
    technician_id INTEGER NOT NULL REFERENCES technicians(technician_id),
    visit_id INTEGER UNIQUE REFERENCES visits(visit_id),
    waitlist_id INTEGER UNIQUE REFERENCES waiting_list(waitlist_id),
    visit_date DATE NOT NULL,
    time_slot TIME NOT NULL,
    reason TEXT NOT NULL,

    UNIQUE (technician_id, visit_date, time_slot),

    CHECK (time_slot IN ('09:00', '11:00', '14:00', '16:00')),

    CHECK (
        (visit_id IS NOT NULL AND waitlist_id IS NULL)
        OR
        (visit_id IS NULL AND waitlist_id IS NOT NULL)
    )
);