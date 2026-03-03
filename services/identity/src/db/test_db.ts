import { Client } from "pg";
import dotenv from "dotenv";
import path from "path";

dotenv.config({ path: path.join(__dirname, "../../../../.env") });

async function createDb() {
    const dbUrl = process.env.DATABASE_URL || "";
    console.log("Found URL:", dbUrl.replace(/:[^:@]+@/, ":****@")); // Hide password

    // Parse URL to connect to the 'postgres' default database first
    const match = dbUrl.match(/postgresql:\/\/([^:]+):([^@]+)@([^:]+):(\d+)\/(.+)/);
    if (!match) {
        console.error("Invalid DATABASE_URL format");
        process.exit(1);
    }

    const [_, user, password, host, port, dbname] = match;

    console.log(`Attempting to connect to default 'postgres' database as user '${user}'...`);
    const client = new Client({
        user,
        password,
        host,
        port: parseInt(port),
        database: 'postgres'
    });

    try {
        await client.connect();
        console.log("Successfully authenticated!");

        const res = await client.query(`SELECT 1 FROM pg_database WHERE datname = '${dbname}'`);
        if (res.rowCount === 0) {
            console.log(`Database '${dbname}' does not exist. Creating...`);
            await client.query(`CREATE DATABASE "${dbname}"`);
            console.log("Database created successfully!");
        } else {
            console.log(`Database '${dbname}' already exists.`);
        }
    } catch (err) {
        console.error("\nPostgreSQL Connection Error:");
        console.error((err as any).message);
        if ((err as any).code === '28P01') {
            console.error("\nERROR: The password for the PostgreSQL user is incorrect.");
            console.error("Please update the DATABASE_URL in your .env file with the correct password.");
        }
        process.exit(1);
    } finally {
        await client.end();
    }
}

createDb();
