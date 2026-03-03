import fs from "fs";
import path from "path";
import dotenv from "dotenv";

// Load root .env file BEFORE importing pool
dotenv.config({ path: path.join(__dirname, "../../../../.env") });

async function initDb() {
    const { getPool } = await import("./pool");

    console.log("Connecting to PostgreSQL...");
    const pool = getPool();
    try {
        const schemaPath = path.join(__dirname, "schema.sql");
        const schemaSql = fs.readFileSync(schemaPath, "utf-8");
        console.log("Applying schema...");
        await pool.query(schemaSql);

        // Insert a default test user if empty
        const { rowCount } = await pool.query(`SELECT 1 FROM users LIMIT 1`);
        if (rowCount === 0) {
            console.log("Inserting demo AGENT user (agent@example.com)...");
            await pool.query(`
        INSERT INTO users (email, google_id, role, name)
        VALUES ('agent@example.com', 'agent123', 'AGENT', 'Demo Agent')
      `);
            console.log("Inserting demo ADMIN user (admin@example.com)...");
            await pool.query(`
        INSERT INTO users (email, google_id, role, name)
        VALUES ('admin@example.com', 'admin123', 'ADMIN', 'Demo Admin')
      `);
        }

        // Insert test folder mappings if empty
        const { rowCount: mappingsCount } = await pool.query(`SELECT 1 FROM folder_role_mappings LIMIT 1`);
        if (mappingsCount === 0) {
            console.log("Inserting dummy folder mapping...");
            await pool.query(`
         INSERT INTO folder_role_mappings (folder_id, folder_name, roles)
         VALUES ('1A2B3C4D5E6F7G8H9I', 'Root Real Estate Documents', ARRAY['AGENT', 'MANAGER', 'ADMIN'])
       `);
        }

        console.log("Database initialized successfully!");
    } catch (err) {
        console.error("Error initializing database:", err);
        process.exit(1);
    } finally {
        pool.end();
    }
}

initDb();
