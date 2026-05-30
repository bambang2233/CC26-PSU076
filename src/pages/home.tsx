import { useState } from "react"
import { Button } from "@/components/ui/button"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuGroup,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { IconUpload, IconFile, IconX, IconChevronDown } from "@tabler/icons-react"
import {
  Empty,
  EmptyContent,
  EmptyDescription,
  EmptyHeader,
} from "@/components/ui/empty"
import { useNavigate } from "react-router-dom"
import { readCandidateDocuments } from "@/lib/cv-reader"

const acceptedDocumentTypes = [
  "application/pdf",
  "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
  "text/plain",
  "image/png",
  "image/jpeg",
  "image/webp",
]

export default function HomePage() {
  const navigate = useNavigate()

  const [cvFile, setCvFile] = useState<File | null>(null)
  const [certificateFiles, setCertificateFiles] = useState<File[]>([])
  const [isReading, setIsReading] = useState(false)
  const [errorMessage, setErrorMessage] = useState<string | null>(null)

  const isAcceptedFile = (selectedFile: File) => {
    return acceptedDocumentTypes.includes(selectedFile.type)
  }

  const handleCvFile = (selectedFile: File) => {
    if (isAcceptedFile(selectedFile)) {
      setCvFile(selectedFile)
      setErrorMessage(null)
    } else {
      setErrorMessage("Only PDF, DOCX, TXT, PNG, JPG, or WEBP files are allowed.")
    }
  }

  const handleCvInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files?.[0]) handleCvFile(e.target.files[0])
  }

  const handleCertificateInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = Array.from(e.target.files ?? [])
    const validFiles = files.filter(isAcceptedFile)

    setCertificateFiles(validFiles)
    setErrorMessage(
      validFiles.length === files.length
        ? null
        : "Some certificate files were ignored because the format is unsupported.",
    )
  }

  const handleRemoveCv = () => setCvFile(null)

  const handleRemoveCertificates = () => setCertificateFiles([])

  const handleAnalyze = async () => {
    if (!cvFile) return

    setIsReading(true)
    setErrorMessage(null)

    try {
      const parsedCandidate = await readCandidateDocuments(cvFile, certificateFiles)
      sessionStorage.setItem("yourpathParsedCandidate", JSON.stringify(parsedCandidate))
      navigate("/result", { state: parsedCandidate })
    } catch (error) {
      setErrorMessage(
        error instanceof Error
          ? error.message
          : "Unable to read the uploaded document.",
      )
    } finally {
      setIsReading(false)
    }
  }

  return (
    <div className="flex min-h-svh p-6 items-center justify-center">
      <div className="flex max-w-md min-w-0 flex-col gap-4 text-sm leading-loose">
        
        <div className="flex flex-col items-center text-center">
          <h1 className="font-bold text-2xl">YourPath</h1>
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <Button className="px-12 rounded-2xl w-48 relative">
                <span className="w-full text-center">Data Science</span>
                <IconChevronDown stroke={2} className="absolute right-3" />
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent>
              <DropdownMenuGroup>
                <DropdownMenuItem>IT Governance</DropdownMenuItem>
                <DropdownMenuItem>Digital Product Development</DropdownMenuItem>
                <DropdownMenuItem>Data Science</DropdownMenuItem>
                <DropdownMenuItem>Information and Cyber Security</DropdownMenuItem>
                <DropdownMenuItem>Infrastructure and Technology</DropdownMenuItem>
                <DropdownMenuItem>IT Services</DropdownMenuItem>
              </DropdownMenuGroup>
            </DropdownMenuContent>
          </DropdownMenu>
        </div>

        <div className="mt-12">
          <p className="text-center leading-tight text-muted-foreground">
            Upload your CV,<br/><span>get your insights.</span>
          </p>

          {!cvFile ? (
            <Empty className="border border-dashed mt-4 h-60 w-60">
              <EmptyHeader>
                <IconUpload />
                <EmptyDescription className="mt-4">
                  Drop your CV here.
                </EmptyDescription>
              </EmptyHeader>
              <EmptyContent>
                <label htmlFor="cv-upload">
                  <Button variant="outline" size="sm" asChild>
                    <span>Upload Files</span>
                  </Button>
                </label>
                <input
                  id="cv-upload"
                  type="file"
                  accept=".pdf,.docx,.txt,.png,.jpg,.jpeg,.webp"
                  className="hidden"
                  onChange={handleCvInputChange}
                />
              </EmptyContent>
            </Empty>

          ) : (
            <div className="border border-primary/40 bg-primary/5 rounded-lg mt-4 h-60 w-60 flex flex-col items-center justify-center gap-3">
              <IconFile size={36} className="text-primary" />
              <div className="text-center px-4">
                <p className="font-medium text-sm w-60">{cvFile.name}</p>
                <p className="text-xs text-muted-foreground">
                  {(cvFile.size / 1024).toFixed(1)} KB
                </p>
              </div>
              <Button
                variant="ghost"
                size="sm"
                className="text-destructive hover:text-destructive gap-1"
                onClick={handleRemoveCv}
              >
                <IconX size={14} /> Remove
              </Button>
            </div>
          )}
        </div>

        <div className="flex flex-col gap-2">
          <label htmlFor="certificate-upload">
            <Button variant="outline" className="w-full rounded-2xl" asChild>
              <span>Upload Certificates</span>
            </Button>
          </label>
          <input
            id="certificate-upload"
            type="file"
            accept=".pdf,.docx,.txt,.png,.jpg,.jpeg,.webp"
            multiple
            className="hidden"
            onChange={handleCertificateInputChange}
          />
          {certificateFiles.length > 0 && (
            <div className="rounded-md border bg-muted/30 p-3 text-xs">
              <div className="flex items-center justify-between gap-3">
                <span>{certificateFiles.length} certificate file(s) selected</span>
                <Button variant="ghost" size="sm" onClick={handleRemoveCertificates}>
                  Clear
                </Button>
              </div>
            </div>
          )}
        </div>

        {errorMessage && (
          <p className="rounded-md border border-destructive/40 bg-destructive/10 p-3 text-xs text-destructive">
            {errorMessage}
          </p>
        )}

        <Button
          className="p-4 rounded-2xl"
          disabled={!cvFile || isReading}
          onClick={handleAnalyze}
        >
          {isReading ? "Reading CV..." : "Analyze"}
        </Button>
        <Button
            className="text-white hover:text-white/80 "
            variant="link"
            onClick={() => navigate("/login")}
            >
            Already have an account?
        </Button>
      </div>
    </div>
  )
}
