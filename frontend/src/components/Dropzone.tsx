import { ArrowDown, ArrowUp, FileText, Trash2, UploadCloud } from 'lucide-react'
import { useRef, useState } from 'react'

interface DropzoneProps {
  accept: string
  multiple: boolean
  files: File[]
  maxUploadMb: number
  label?: string
  onChange: (files: File[]) => void
}

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`
}

export function Dropzone({
  accept,
  multiple,
  files,
  maxUploadMb,
  label,
  onChange,
}: DropzoneProps) {
  const inputRef = useRef<HTMLInputElement>(null)
  const [dragging, setDragging] = useState(false)

  const handleIncoming = (incoming: FileList | null) => {
    if (!incoming || incoming.length === 0) return
    const list = Array.from(incoming)
    if (multiple) {
      onChange([...files, ...list])
    } else {
      onChange([list[0]])
    }
  }

  const moveFile = (idx: number, delta: -1 | 1) => {
    const target = idx + delta
    if (target < 0 || target >= files.length) return
    const copy = [...files]
    const [item] = copy.splice(idx, 1)
    copy.splice(target, 0, item)
    onChange(copy)
  }

  const removeFile = (idx: number) => {
    onChange(files.filter((_, i) => i !== idx))
  }

  return (
    <div>
      <div
        className={`dropzone ${dragging ? 'dragging' : ''}`}
        onClick={() => inputRef.current?.click()}
        onDragOver={(e) => {
          e.preventDefault()
          setDragging(true)
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => {
          e.preventDefault()
          setDragging(false)
          handleIncoming(e.dataTransfer.files)
        }}
      >
        <input
          ref={inputRef}
          type="file"
          accept={accept}
          multiple={multiple}
          style={{ display: 'none' }}
          onChange={(e) => {
            handleIncoming(e.target.files)
            e.target.value = ''
          }}
        />
        <UploadCloud size={34} color="var(--accent)" />
        <p className="dropzone-title">
          {label ||
            (multiple
              ? 'Arraste e solte os arquivos aqui ou clique para selecionar'
              : 'Arraste e solte o arquivo aqui ou clique para selecionar')}
        </p>
        <p className="dropzone-sub">
          Tamanho máximo por envio: {maxUploadMb} MB
        </p>
      </div>

      {files.length > 0 && (
        <div className="file-list">
          {files.map((f, idx) => (
            <div key={`${f.name}-${idx}`} className="file-row">
              <div className="file-info">
                <FileText size={16} color="var(--accent)" />
                <span className="file-name">{f.name}</span>
                <span className="file-size">{formatBytes(f.size)}</span>
              </div>
              <div style={{ display: 'flex', gap: 6 }}>
                {multiple && (
                  <>
                    <button
                      type="button"
                      className="icon-btn"
                      onClick={() => moveFile(idx, -1)}
                      disabled={idx === 0}
                      title="Mover para cima"
                    >
                      <ArrowUp size={15} />
                    </button>
                    <button
                      type="button"
                      className="icon-btn"
                      onClick={() => moveFile(idx, 1)}
                      disabled={idx === files.length - 1}
                      title="Mover para baixo"
                    >
                      <ArrowDown size={15} />
                    </button>
                  </>
                )}
                <button
                  type="button"
                  className="icon-btn"
                  onClick={() => removeFile(idx)}
                  title="Remover arquivo"
                >
                  <Trash2 size={15} />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
