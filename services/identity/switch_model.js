const { Client } = require('pg');
const path = require('path');
require('dotenv').config({ path: path.join(__dirname, '../../.env') });

async function run() {
    const c = new Client({ connectionString: process.env.DATABASE_URL });
    await c.connect();
    const provider = 'gemini';
    const modelName = process.env.GEMINI_CHAT_MODEL || 'gemini-flash-latest';

    await c.query(
        'INSERT INTO active_model_config (provider, model_name, updated_at, updated_by) VALUES ($1, $2, NOW(), $3)',
        [provider, modelName, 'system-switch']
    );

    console.log(`Successfully switched active model to ${provider}:${modelName}`);
    await c.end();
}

run().catch(console.error);
