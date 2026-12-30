
const complaintForm = document.getElementById("complaintForm");

if (complaintForm) {
    complaintForm.addEventListener("submit", async function(event) {
        event.preventDefault();

        const message = document.getElementById("message");
        const submitButton = complaintForm.querySelector("button");

        message.textContent = "Analysing image and submitting complaint...";
        submitButton.disabled = true;

        try {
            const formData = new FormData(complaintForm);

            const response = await fetch("/api/complaints", {
                method: "POST",
                body: formData
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.error || "Submission failed");
            }

            message.textContent =
                "Complaint submitted! Your ID is " +
                data.complaint.complaint_code;

            complaintForm.reset();

        } catch (error) {
            message.textContent = error.message;
        } finally {
            submitButton.disabled = false;
        }
    });
}
