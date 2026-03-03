import React, { useRef, useState } from "react";
import { uploadFile } from "../api/ingestClient";

export const UploadButton: React.FC = () => {
    const fileInputRef = useRef<HTMLInputElement>(null);
    const [uploading, setUploading] = useState(false);
    const [status, setStatus] = useState<string | null>(null);

    const handleFileChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
        const file = e.target.files?.[0];
        if (!file) return;

        setUploading(true);
        setStatus("Uploading...");

        try {
            const result = await uploadFile(file);
            setStatus(`✅ Success: Indexed ${result.chunks} chunks`);
            setTimeout(() => setStatus(null), 5000);
        } catch (err: any) {
            console.error("Upload failed", err);
            setStatus(`❌ Error: ${err.response?.data?.detail || "Upload failed"}`);
        } finally {
            setUploading(false);
            if (fileInputRef.current) fileInputRef.current.value = "";
        }
    };

    return (
        <div className="upload-container">
            <input
                type="file"
                ref={fileInputRef}
                onChange={handleFileChange}
                style={{ display: "none" }}
                accept=".pdf,.docx"
            />
            <button
                className="upload-trigger-btn"
                onClick={() => fileInputRef.current?.click()}
                disabled={uploading}
                title="Manually upload a document"
            >
                {uploading ? "⌛" : "📎"}
            </button>
            {status && <span className="upload-status-hint">{status}</span>}
        </div>
    );
};
