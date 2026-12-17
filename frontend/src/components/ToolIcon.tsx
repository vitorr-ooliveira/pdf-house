import {
  Archive,
  Combine,
  FileImage,
  FileSpreadsheet,
  FileText,
  Hash,
  Image as ImageIcon,
  Layers,
  Lock,
  Minimize2,
  PenTool,
  ScanText,
  Scissors,
  ShieldCheck,
  Stamp,
  Unlock,
} from 'lucide-react'
import { ToolId } from '../types'

export function ToolIcon({ id, size = 20 }: { id: ToolId; size?: number }) {
  switch (id) {
    case 'merge':
      return <Combine size={size} />
    case 'split':
      return <Scissors size={size} />
    case 'organize':
      return <Layers size={size} />
    case 'compress':
      return <Minimize2 size={size} />
    case 'unlock':
      return <Unlock size={size} />
    case 'protect':
      return <Lock size={size} />
    case 'images-to-pdf':
      return <ImageIcon size={size} />
    case 'pdf-to-images':
      return <FileImage size={size} />
    case 'office-to-pdf':
      return <FileText size={size} />
    case 'pdf-to-word':
      return <FileText size={size} />
    case 'pdf-to-excel':
      return <FileSpreadsheet size={size} />
    case 'ocr':
      return <ScanText size={size} />
    case 'pdfa':
      return <Archive size={size} />
    case 'watermark':
      return <Stamp size={size} />
    case 'page-numbers':
      return <Hash size={size} />
    case 'sign-visual':
      return <PenTool size={size} />
    default:
      return <ShieldCheck size={size} />
  }
}
