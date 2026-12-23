import { useRef, useState } from 'react'
import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  FileText,
  Loader2,
  Trash2,
  UploadCloud,
  XCircle,
} from 'lucide-react'
import { api } from '../services/api'

function formatBytes(bytes) {
  if (!bytes) return '0 B'
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`
}

export function UploadPapersPage({ maxUploadSizeMb = 25, onUploadComplete, onNavigate }) {
  const inputRef = useRef(null)
  const [selectedFiles, setSelectedFiles] = useState([])
  const [isDragging, setIsDragging] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [error, setError] = useState(null)
  const [uploadReport, setUploadReport] = useState(null)

  function addFiles(fileList) {
    const incoming = Array.from(fileList || [])
    if (incoming.length === 0) return
    setError(null)
    setSelectedFiles((prev) => {
      const existingKeys = new Set(prev.map((f) => `${f.name}-${f.size}`))
      const uniqueNew = incoming.filter((f) => !existingKeys.has(`${f.name}-${f.size}`))
      return [...prev, ...uniqueNew]
    })
  }

  function removeFile(index) {
    setSelectedFiles((prev) => prev.filter((_, idx) => idx !== index))
  }

  async function handleUpload() {
    if (selectedFiles.length === 0) {
      setError('Select at least one PDF file before uploading.')
      return
    }
    setUploading(true)
    setError(null)
    setUploadReport(null)

    try {
      const result = await api.uploadPapers(selectedFiles)
      setUploadReport(result)
      setSelectedFiles([])
      if (onUploadComplete) {
        await onUploadComplete()
      }
    } catch (err) {
      setError(err.message || 'Upload failed. Please check your PDF files and try again.')
    } finally {
      setUploading(false)
    }
  }

  return (
    <div className="space-y-6">
      <section className="rounded-xl border border-slate-200 bg-surface p-6 shadow-subtle">
        <div className="flex flex-col justify-between gap-2 sm:flex-row sm:items-center">
          <div>
            <h2 className="text-base font-semibold text-navy">Upload Research Paper PDFs</h2>
            <p className="mt-1 text-sm text-slate-600">
              PyMuPDF extracts text, page numbers, title, authors, abstract, keywords, and academic sections.
            </p>
          </div>
          <span className="self-start rounded-full bg-slate-100 px-3 py-1 text-xs font-medium text-slate-700">
            Max {maxUploadSizeMb} MB / PDF
          </span>
        </div>

        <div
          onDragOver={(e) => {
            e.preventDefault()
            setIsDragging(true)
          }}
          onDragLeave={() => setIsDragging(false)}
          onDrop={(e) => {
            e.preventDefault()
            setIsDragging(false)
            addFiles(e.dataTransfer.files)
          }}
          onClick={() => inputRef.current?.click()}
          className={`mt-5 flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed px-6 py-10 text-center transition ${
            isDragging
              ? 'border-primary bg-primary/5'
              : 'border-slate-300 bg-canvas/50 hover:border-primary/60 hover:bg-canvas'
          }`}
        >
          <input
            ref={inputRef}
            type="file"
            accept=".pdf,application/pdf"
            multiple
            className="hidden"
            onChange={(e) => {
              addFiles(e.target.files)
              e.target.value = ''
            }}
          />
          <div className="flex h-12 w-12 items-center justify-center rounded-full bg-primary/10 text-primary">
            <UploadCloud className="h-6 w-6" />
          </div>
          <p className="mt-3 text-sm font-semibold text-navy">
            Drag and drop research PDFs here, or click to browse
          </p>
          <p className="mt-1 text-xs text-slate-500">
            Supports multiple text-selectable PDF files. Scanned PDFs are detected and flagged cleanly.
          </p>
        </div>

        {selectedFiles.length > 0 && (
          <div className="mt-5 space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                Selected Files ({selectedFiles.length})
              </h3>
              <button
                type="button"
                onClick={() => setSelectedFiles([])}
                className="text-xs font-medium text-slate-500 hover:text-rose-600"
              >
                Clear all
              </button>
            </div>

            <ul className="divide-y divide-slate-100 rounded-lg border border-slate-200 bg-canvas/40">
              {selectedFiles.map((file, idx) => {
                const isPdf = file.name.toLowerCase().endsWith('.pdf')
                const tooBig = file.size > maxUploadSizeMb * 1024 * 1024
                return (
                  <li key={`${file.name}-${file.size}`} className="flex items-center justify-between px-4 py-2.5">
                    <div className="flex min-w-0 items-center gap-3">
                      <FileText className="h-4 w-4 shrink-0 text-primary" />
                      <div className="min-w-0">
                        <p className="truncate text-sm font-medium text-navy">{file.name}</p>
                        <p className="text-xs text-slate-500">
                          {formatBytes(file.size)}
                          {!isPdf && <span className="ml-2 text-rose-600">• Not a .pdf file</span>}
                          {tooBig && (
                            <span className="ml-2 text-rose-600">
                              • Exceeds {maxUploadSizeMb} MB limit
                            </span>
                          )}
                        </p>
                      </div>
                    </div>
                    <button
                      type="button"
                      onClick={() => removeFile(idx)}
                      className="rounded-md p-1.5 text-slate-400 hover:bg-slate-200/70 hover:text-rose-600"
                      aria-label={`Remove ${file.name}`}
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </li>
                )
              })}
            </ul>

            <div className="flex justify-end">
              <button
                type="button"
                onClick={handleUpload}
                disabled={uploading}
                className="inline-flex items-center gap-2 rounded-lg bg-primary px-5 py-2.5 text-sm font-medium text-white shadow-sm transition hover:bg-indigo-600 disabled:opacity-60"
              >
                {uploading ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" />
                    <span>Uploading &amp; Extracting...</span>
                  </>
                ) : (
                  <>
                    <UploadCloud className="h-4 w-4" />
                    <span>Upload &amp; Extract ({selectedFiles.length})</span>
                  </>
                )}
              </button>
            </div>
          </div>
        )}

        {error && (
          <div className="mt-4 flex items-center gap-2 rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">
            <XCircle className="h-4 w-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}
      </section>

      {uploadReport && (
        <section className="rounded-xl border border-slate-200 bg-surface p-6 shadow-subtle">
          <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
            <div>
              <h3 className="text-base font-semibold text-navy">Upload &amp; Extraction Results</h3>
              <p className="text-xs text-slate-500">
                {uploadReport.uploaded_count} succeeded · {uploadReport.failed_count} failed
              </p>
            </div>
            <button
              type="button"
              onClick={() => onNavigate('papers')}
              className="inline-flex items-center gap-1.5 rounded-lg bg-navy px-3.5 py-2 text-xs font-medium text-white transition hover:bg-slate-800"
            >
              <span>View My Research Papers</span>
              <ArrowRight className="h-3.5 w-3.5" />
            </button>
          </div>

          <ul className="mt-4 space-y-3">
            {uploadReport.results.map((item, index) => (
              <li
                key={`${item.filename}-${index}`}
                className={`rounded-lg border p-4 ${
                  !item.success
                    ? 'border-rose-200 bg-rose-50/70'
                    : item.paper?.is_scanned
                      ? 'border-amber-200 bg-amber-50/70'
                      : 'border-emerald-200 bg-emerald-50/60'
                }`}
              >
                <div className="flex items-start gap-3">
                  {!item.success ? (
                    <XCircle className="mt-0.5 h-5 w-5 shrink-0 text-rose-600" />
                  ) : item.paper?.is_scanned ? (
                    <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-amber-600" />
                  ) : (
                    <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-emerald-600" />
                  )}

                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <p className="text-sm font-semibold text-navy">{item.filename}</p>
                      {item.paper && (
                        <span className="rounded-full bg-white/80 px-2.5 py-0.5 text-xs font-medium text-slate-700 ring-1 ring-slate-200">
                          {item.paper.page_count} pages · {item.paper.processing_status}
                        </span>
                      )}
                    </div>

                    {item.error && <p className="mt-1 text-xs text-rose-700">{item.error}</p>}

                    {item.paper && (
                      <>
                        {item.paper.title && (
                          <p className="mt-1 text-xs font-medium text-slate-700">
                            Extracted Title: {item.paper.title}
                          </p>
                        )}
                        {item.paper.status_message && (
                          <p className="mt-1 text-xs text-slate-600">{item.paper.status_message}</p>
                        )}
                      </>
                    )}
                  </div>
                </div>
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  )
}
