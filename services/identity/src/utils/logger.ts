import winston from "winston";

const { combine, timestamp, json, errors, colorize, simple } = winston.format;

const isProduction = process.env.NODE_ENV === "production";

export const logger = winston.createLogger({
    level: process.env.LOG_LEVEL || "info",
    format: isProduction
        ? combine(errors({ stack: true }), timestamp(), json())
        : combine(
            errors({ stack: true }),
            timestamp({ format: "HH:mm:ss" }),
            colorize(),
            simple()
        ),
    transports: [new winston.transports.Console()],
    defaultMeta: { service: "identity" },
});
