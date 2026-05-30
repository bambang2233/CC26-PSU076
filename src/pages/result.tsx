import { Button } from "@/components/ui/button"
import { Card, CardContent } from "@/components/ui/card"
import { IconArrowBackUp } from '@tabler/icons-react';
import type { ParsedCandidate } from "@/lib/cv-reader"
import { useMemo } from "react"
import { useLocation, useNavigate } from "react-router-dom"

export default function ResultPage() {
    const navigate = useNavigate()
    const location = useLocation()
    const parsedCandidate = useMemo(() => {
        if (location.state) return location.state as ParsedCandidate

        const stored = sessionStorage.getItem("yourpathParsedCandidate")
        return stored ? (JSON.parse(stored) as ParsedCandidate) : null
    }, [location.state])

    const recommendations = [
        "Send combined_cleaned_text to the separate TensorFlow SKKNI level model.",
        "Use detected skills and certificate evidence as additional context for gap analysis.",
        "Do not use OCR output as a final SKKNI decision without the trained model.",
    ]

    return (
        <div className="flex min-h-svh p-6 items-center justify-center">
        <div className="flex max-w-md min-w-0 flex-col gap-4 text-sm leading-loose">
            <Button 
                className="text-white hover:text-white/80 w-fit justify-start pl-0 mt-6" 
                variant="link"
                onClick={() => navigate("/")}
                >
                <IconArrowBackUp stroke={2} className="mr-2 h-4 w-4" /> Back to Home
            </Button>
            <div className="flex flex-col items-center text-center">
            <h1 className="font-bold text-2xl">CV Reading Result</h1>
            </div>
            <div className="text-center">
                <div className="flex mx-auto h-20 w-20 my-4 items-center justify-center rounded-full bg-muted text-3xl font-bold text-foreground">
                {parsedCandidate?.detected_skills.length ?? 0}
                </div>
                <h2>Detected Skill Hints</h2>
                <h3 className="font-bold text-xl">
                    {parsedCandidate?.cv.file_name ?? "No document parsed yet"}
                </h3>
            </div>
            <div className="text-center text-white/85 leading-tight mt-8">
                <h4>Preprocessing Output<br/><span>for SKKNI Model</span></h4>
                <div className="flex flex-col mt-4 gap-4">
                <Card>
                    <CardContent>
                        Extraction method: {parsedCandidate?.cv.extraction_method ?? "-"}
                    </CardContent>
                </Card>
                <Card>
                    <CardContent>
                        Certificates parsed: {parsedCandidate?.certificates.length ?? 0}
                    </CardContent>
                </Card>
                <Card>
                    <CardContent>
                        Skills: {parsedCandidate?.detected_skills.join(", ") || "No skill hints detected"}
                    </CardContent>
                </Card>
                <Card>
                    <CardContent>
                        Certifications: {parsedCandidate?.detected_certifications.join(", ") || "No certification hints detected"}
                    </CardContent>
                </Card>
                {recommendations.map((recommendation) => (
                    <Card key={recommendation}>
                        <CardContent>{recommendation}</CardContent>
                    </Card>
                ))}
                </div>
            </div>
            <Button
                className="text-white hover:text-white/80 "
                variant="link"
                onClick={() => navigate("/register")}
                >
                Save my result!
            </Button>
        </div>
        </div>
    )
}
