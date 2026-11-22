"use client";
import { useCallback, useState } from "react";
import { useDropzone, type FileRejection } from "react-dropzone";
import { analyzeLinkedin, LinkedInAnalysis } from "@/lib/api";
import { FileText, CheckCircle, AlertCircle, Linkedin } from "lucide-react";

interface Props {
  onResult: (result: LinkedInAnalysis) => void;
}

type Status = "idle" | "uploading" | "success" | "error";
const MAX_FILE_BYTES = 10 * 1024 * 1024;

export default function LinkedinUploader({ onResult }: Props) {
  const [status, setStatus] = useState<Status>("idle");
  const [fileName, setFileName] = useState("");
  const [errorMsg, setErrorMsg] = useState("");

  const onDrop = useCallback(
    async (accepted: File[]) => {
      if (!accepted.length) return;
      const file = accepted[0];
      if (!file.name.toLowerCase().endsWith(".pdf")) {
        setErrorMsg("Only PDF files allowed.");
        setStatus("error");
        return;
      }
      if (file.size > MAX_FILE_BYTES) {
        setErrorMsg("File too large. Max size is 10MB.");
        setStatus("error");
        return;
      }

      setFileName(file.name);
      setStatus("uploading");
      setErrorMsg("");

      try {
        const result = await analyzeLinkedin(file);
        setStatus("success");
        onResult(result);
      } catch (e: unknown) {
        setErrorMsg((e as Error).message ?? "Analysis failed");
        setStatus("error");
      }
    },
    [onResult],
  );

  const onDropRejected = useCallback((rejections: FileRejection[]) => {
    const first = rejections[0];
    if (!first) return;
    const code = first.errors[0]?.code;
    if (code === "file-too-large") {
      setErrorMsg("File too large. Max size is 10MB.");
    } else if (code === "file-invalid-type") {
      setErrorMsg("Only PDF files allowed.");
    } else {
      setErrorMsg("Invalid file. Please upload a single PDF under 10MB.");
    }
    setStatus("error");
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    onDropRejected,
    accept: { "application/pdf": [".pdf"] },
    maxFiles: 1,
    maxSize: MAX_FILE_BYTES,
  });

  const activeBorderColor = "#0A66C2"; // LinkedIn Blue
  const borderColorDefault = "rgba(10, 102, 194, 0.2)";
  const errorBorderColor = "#EF4444";
  const successBorderColor = "#10B981";

  return (
    <div
      {...getRootProps()}
      className={`p-12 flex flex-col items-center justify-center gap-6 cursor-pointer transition-all border-dashed border-2 rounded-[32px] bg-card border-border shadow-sm group hover:border-brand-blue/40 ${
        isDragActive
          ? "bg-brand-blue/5 border-brand-blue scale-[0.99] shadow-inner"
          : "hover:bg-muted/40"
      }`}
      style={{
        borderColor: isDragActive
          ? activeBorderColor
          : status === "success"
            ? successBorderColor
            : status === "error"
              ? errorBorderColor
              : borderColorDefault,
        minHeight: "320px",
      }}
    >
      <input {...getInputProps()} />

      {status === "idle" && (
        <>
          <div className="w-20 h-20 flex items-center justify-center rounded-[28px] bg-brand-blue/10 text-brand-blue transition-transform shadow-xs border border-brand-blue/20">
            <Linkedin size={36} strokeWidth={1.5} />
          </div>
          <div className="text-center space-y-3">
            <p className="font-display font-bold text-2xl text-foreground tracking-tight">
              {isDragActive ? "Drop your profile!" : "Analyze LinkedIn Profile"}
            </p>
            <p className="max-w-md text-sm font-medium text-muted-foreground leading-relaxed">
              Export your LinkedIn profile to PDF and drop it here. We&apos;ll
              analyze your headline, about, and experience.
            </p>
            <div className="flex items-center justify-center gap-4 pt-1">
              <span className="text-brand-blue font-bold cursor-pointer text-sm hover:underline">
                Browse PDF
              </span>
              <span className="w-1 h-1 rounded-full bg-border" />
              <span className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                Max 10MB
              </span>
            </div>
          </div>
        </>
      )}

      {status === "uploading" && (
        <>
          <div className="w-20 h-20 flex items-center justify-center rounded-[28px] bg-brand-blue/10 text-brand-blue animate-pulse">
            <FileText size={36} strokeWidth={1.5} />
          </div>
          <div className="text-center space-y-3">
            <p className="font-display font-bold text-2xl text-foreground tracking-tight">
              Analyzing Intelligence...
            </p>
            <div className="flex flex-col items-center gap-4">
              <p className="text-sm font-medium text-muted-foreground">
                Scanning sections · Applying industry benchmarks
              </p>
              <div className="w-64 h-2 bg-muted rounded-full overflow-hidden border border-border shadow-inner">
                <div className="h-full bg-linear-to-r from-blue-600 to-cyan-500 animate-[loading_2s_ease-in-out_infinite]" />
              </div>
            </div>
          </div>
        </>
      )}

      {status === "success" && (
        <>
          <div className="w-20 h-20 flex items-center justify-center rounded-[28px] bg-emerald-500/10 text-emerald-500 shadow-xs border border-emerald-500/20">
            <CheckCircle size={38} strokeWidth={1.5} />
          </div>
          <div className="text-center space-y-3">
            <p className="font-display font-bold text-2xl text-emerald-600 dark:text-emerald-400 tracking-tight">
              Optimization Complete!
            </p>
            <p className="text-xs font-semibold text-muted-foreground bg-muted border border-border px-4 py-1.5 rounded-full inline-block">
              {fileName} · Scored & Analyzed
            </p>
          </div>
        </>
      )}

      {status === "error" && (
        <>
          <div className="w-20 h-20 flex items-center justify-center rounded-[28px] bg-red-500/10 text-red-500 shadow-xs border border-red-500/20">
            <AlertCircle size={38} strokeWidth={1.5} />
          </div>
          <div className="text-center space-y-3">
            <p className="font-display font-bold text-2xl text-red-600 dark:text-red-400 tracking-tight">
              Analysis Failed
            </p>
            <p className="text-xs font-semibold text-muted-foreground bg-muted border border-border px-4 py-1.5 rounded-full inline-block">
              {errorMsg}
            </p>
          </div>
        </>
      )}
    </div>
  );
}
