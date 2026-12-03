import { useRef, useState } from "react";
import clsx from "clsx";
import { FileText, UploadCloud, X } from "lucide-react";

function formatSize(bytes) {
    if (!bytes) return "0 KB";
    if (bytes < 1024 * 1024) return `${Math.max(1, Math.round(bytes / 1024))} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

export function FileDropzone({ file, onFileSelect, onClear }) {
    const inputRef = useRef(null);
    const [dragging, setDragging] = useState(false);

    const handleDrop = (e) => {
        e.preventDefault();
        setDragging(false);
        const dropped = e.dataTransfer?.files?.[0];
        if (dropped) {
            onFileSelect(dropped);
        }
    };

    const handleDragOver = (e) => {
        e.preventDefault();
        if (!dragging) setDragging(true);
    };

    const handleDragLeave = () => {
        setDragging(false);
    };

    if (file) {
        const ext = file.name.split(".").pop()?.toUpperCase() || "FILE";
        return (
            <div className="file-dropzone file-dropzone--filled">
                <div className="file-dropzone__file-row">
                    <div className="file-dropzone__file-meta">
                        <span className="file-dropzone__icon">
                            <FileText size={16} />
                        </span>
                        <div style={{ minWidth: 0 }}>
                            <p className="file-dropzone__file-name">{file.name}</p>
                            <p className="file-dropzone__file-size">
                                {ext} &bull; {formatSize(file.size)}
                            </p>
                        </div>
                    </div>
                    <button
                        type="button"
                        className="file-dropzone__clear"
                        onClick={() => {
                            if (inputRef.current) inputRef.current.value = "";
                            onClear();
                        }}
                        aria-label="Remove uploaded file"
                    >
                        <X size={14} />
                    </button>
                </div>
            </div>
        );
    }

    return (
        <label
            htmlFor="resume"
            onDrop={handleDrop}
            onDragOver={handleDragOver}
            onDragLeave={handleDragLeave}
            className={clsx("file-dropzone", dragging && "file-dropzone--dragging")}
        >
            <span className="file-dropzone__icon">
                <UploadCloud size={17} />
            </span>
            <p className="file-dropzone__title">
                {dragging ? "Drop resume here" : "Click to upload or drag & drop"}
            </p>
            <p className="file-dropzone__sub">PDF or DOCX &bull; Max 5 MB</p>
            <input
                ref={inputRef}
                hidden
                type="file"
                id="resume"
                name="resume"
                accept=".pdf,.docx"
                onChange={(e) => {
                    const picked = e.target.files?.[0] || null;
                    onFileSelect(picked);
                }}
            />
        </label>
    );
}
