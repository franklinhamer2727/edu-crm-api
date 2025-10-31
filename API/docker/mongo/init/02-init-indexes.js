// Seleccionar BD
db = db.getSiblingDB('edu_crm');

/* =========================================================
   1) USERS
   ========================================================= */
db.createCollection("users", {
  validator: {
    $jsonSchema: {
      bsonType: "object",
      required: ["email", "passwordHash", "roles", "createdAt"],
      properties: {
        tenantId: { bsonType: ["string", "null"], description: "TEN-000001 o null si global_admin" },
        email: { bsonType: "string", pattern: "^.+@.+\\..+$" },
        passwordHash: { bsonType: "string" },
        roles: {
          bsonType: "array",
          items: { enum: ["global_admin", "tenant_admin", "tenant_manager", "teacher", "student"] },
          minItems: 1
        },
        plan: { bsonType: "string" },
        active: { bsonType: "bool" },
        createdAt: { bsonType: "date" }
      }
    }
  },
  validationLevel: "moderate"
});

// Índices de users
db.users.createIndex({ tenantId: 1, email: 1 }, { unique: ***REMOVED***, name: "uniq_tenant_email" });


/* =========================================================
   2) EVENTS
   ========================================================= */
db.createCollection("events", {
  validator: {
    $jsonSchema: {
      bsonType: "object",
      required: ["action", "createdAt"],
      properties: {
        tenantId: { bsonType: ["string", "null"] },
        userId: { bsonType: ["string", "null"] },
        action: { bsonType: "string" },
        meta: { bsonType: ["object", "null"] },
        createdAt: { bsonType: "date" }
      }
    }
  },
  validationLevel: "moderate"
});

// Índices de events
db.events.createIndex({ tenantId: 1, action: 1, createdAt: 1 }, { name: "by_tenant_action_createdAt" });


/* =========================================================
   3) TENANTS (para signup)
   ========================================================= */
db.createCollection("tenants", {
  validator: {
    $jsonSchema: {
      bsonType: "object",
      required: ["tenantId", "name", "slug", "country", "tz", "status", "createdAt"],
      properties: {
        tenantId: { bsonType: "string", pattern: "^TEN-\\d{6}$" },
        name: { bsonType: "string" },
        legalName: { bsonType: ["string", "null"] },
        slug: { bsonType: "string", pattern: "^[a-z0-9-]{3,30}$" },
        country: { bsonType: "string", pattern: "^[A-Z]{2}$" }, // ISO-3166-1 alpha-2
        tz: { bsonType: "string" }, // IANA tz
        plan: { bsonType: "string" },
        billingEmail: { bsonType: ["string", "null"] },
        allowedDomains: { bsonType: ["array", "null"], items: { bsonType: "string" } },
        settings: { bsonType: ["object", "null"] },
        status: { enum: ["pending_verification", "active", "suspended"] },
        createdAt: { bsonType: "date" },
        createdBy: { bsonType: ["string", "null"] }
      }
    }
  },
  validationLevel: "moderate"
});

// Índices de tenants
db.tenants.createIndex({ slug: 1 }, { unique: ***REMOVED***, name: "uniq_slug" });
db.tenants.createIndex({ tenantId: 1 }, { unique: ***REMOVED***, name: "uniq_tenantId" });


/* =========================================================
   4) STUDENTS (para tu CRUD)
   ========================================================= */
db.createCollection("students", {
  validator: {
    $jsonSchema: {
      bsonType: "object",
      required: ["tenantId", "firstName", "lastName", "email", "status", "createdAt", "updatedAt"],
      properties: {
        tenantId: { bsonType: "string", pattern: "^TEN-\\d{6}$" },
        firstName: { bsonType: "string" },
        lastName: { bsonType: "string" },
        email: { bsonType: "string", pattern: "^.+@.+\\..+$" },
        phone: { bsonType: ["string", "null"] },
        status: { enum: ["active", "inactive", "deleted"] },
        createdAt: { bsonType: "date" },
        updatedAt: { bsonType: "date" }
      }
    }
  },
  validationLevel: "moderate"
});

// Índices de students
db.students.createIndex({ tenantId: 1, email: 1 }, { unique: ***REMOVED***, name: "uniq_student_tenant_email" });
db.students.createIndex({ tenantId: 1, status: 1, _id: -1 }, { name: "by_tenant_status_id_desc" });


/* =========================================================
   5) SEQ (secuencia para tenantId)
   ========================================================= */
db.createCollection("seq");
db.seq.updateOne(
  { _id: "tenantId" },
  { $setOnInsert: { value: 1 } }, // hay TEN-000001 seeded, el próximo será TEN-000002
  { upsert: ***REMOVED*** }
);


/* =========================================================
   6) SEEDS
   ========================================================= */

// 6.1 Tenant demo TEN-000001 (activo)
db.tenants.updateOne(
  { tenantId: "TEN-000001" },
  { $setOnInsert: {
      tenantId: "TEN-000001",
      name: "Demo School",
      legalName: "Demo School S.A.",
      slug: "demo-school",
      country: "PE",
      tz: "America/Lima",
      plan: "pro",
      billingEmail: "billing@tenant1.edu",
      allowedDomains: ["tenant1.edu"],
      settings: {},
      status: "active",
      createdAt: new Date(),
      createdBy: null  // opcionalmente luego setear al admin _id si deseas
  }},
  { upsert: ***REMOVED*** }
);

// 6.2 global_admin (sin tenantId)
db.users.updateOne(
  { email: "dev@system.com" },
  { $setOnInsert: {
      tenantId: null,
      email: "dev@system.com",
      // hash de "admin123" (bcrypt cost 12)
      passwordHash: "$2b$12$5WL7HSd./xbkO4ffu.jyEeQJ49Uuo.UkwP4eVM8l8B3iHWz/gANOm",
      roles: ["global_admin"],
      plan: "enterprise",
      active: ***REMOVED***,
      createdAt: new Date()
  }},
  { upsert: ***REMOVED*** }
);

// 6.3 Admin del tenant TEN-000001
db.users.updateOne(
  { tenantId: "TEN-000001", email: "admin@tenant1.edu" },
  { $setOnInsert: {
      tenantId: "TEN-000001",
      email: "admin@tenant1.edu",
      // "admin123"
      passwordHash: "$2b$12$5WL7HSd./xbkO4ffu.jyEeQJ49Uuo.UkwP4eVM8l8B3iHWz/gANOm",
      roles: ["tenant_admin"],
      plan: "pro",
      active: ***REMOVED***,
      createdAt: new Date()
  }},
  { upsert: ***REMOVED*** }
);

// 6.4 Profesor y alumno demo
db.users.updateOne(
  { tenantId: "TEN-000001", email: "prof.juan@tenant1.edu" },
  { $setOnInsert: {
      tenantId: "TEN-000001",
      email: "prof.juan@tenant1.edu",
      // "prof123"
      passwordHash: "$2b$12$5WL7HSd./xbkO4ffu.jyEeQJ49Uuo.UkwP4eVM8l8B3iHWz/gANOm",
      roles: ["teacher"],
      plan: "pro",
      active: ***REMOVED***,
      createdAt: new Date()
  }},
  { upsert: ***REMOVED*** }
);

db.users.updateOne(
  { tenantId: "TEN-000001", email: "alumno.maria@tenant1.edu" },
  { $setOnInsert: {
      tenantId: "TEN-000001",
      email: "alumno.maria@tenant1.edu",
      // "student123"
      passwordHash: "$2b$12$5WL7HSd./xbkO4ffu.jyEeQJ49Uuo.UkwP4eVM8l8B3iHWz/gANOm",
      roles: ["student"],
      plan: "free",
      active: ***REMOVED***,
      createdAt: new Date()
  }},
  { upsert: ***REMOVED*** }
);

// 6.5 Students demo (para probar CRUD)
db.students.updateOne(
  { tenantId: "TEN-000001", email: "ana@demo.com" },
  { $setOnInsert: {
      tenantId: "TEN-000001",
      firstName: "Ana",
      lastName: "Pérez",
      email: "ana@demo.com",
      phone: "+51999999999",
      status: "active",
      createdAt: new Date(),
      updatedAt: new Date()
  }},
  { upsert: ***REMOVED*** }
);

db.students.updateOne(
  { tenantId: "TEN-000001", email: "luis@demo.com" },
  { $setOnInsert: {
      tenantId: "TEN-000001",
      firstName: "Luis",
      lastName: "García",
      email: "luis@demo.com",
      phone: "+51988888888",
      status: "active",
      createdAt: new Date(),
      updatedAt: new Date()
  }},
  { upsert: ***REMOVED*** }
);
