export type ParsedDocument = {
  file_name: string
  file_type: string
  extraction_method: string
  page_count: number | null
  text: string
  cleaned_text: string
  detected_skills: string[]
  detected_certifications: string[]
  warnings: string[]
}

export type ParsedCandidate = {
  cv: ParsedDocument
  certificates: ParsedDocument[]
  combined_text: string
  combined_cleaned_text: string
  detected_skills: string[]
  detected_certifications: string[]
  note: string
}

const CV_READER_API_URL =
  import.meta.env.VITE_CV_READER_API_URL ?? "http://127.0.0.1:8000"

export async function readCandidateDocuments(
  cvFile: File,
  certificateFiles: File[],
): Promise<ParsedCandidate> {
  const formData = new FormData()
  formData.append("cv_file", cvFile)

  certificateFiles.forEach((file) => {
    formData.append("certificate_files", file)
  })

  const response = await fetch(`${CV_READER_API_URL}/read-cv`, {
    method: "POST",
    body: formData,
  })

  if (!response.ok) {
    const fallback = `Failed to read CV (${response.status})`
    let message = fallback
    try {
      const errorBody = await response.json()
      message = errorBody.detail ?? fallback
    } catch {
      message = fallback
    }
    throw new Error(message)
  }

  return response.json()
}
