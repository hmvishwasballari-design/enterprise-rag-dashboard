javascript
async function askQuestion() {

    const query =
        document
        .getElementById(
            "query"
        ).value;

    const response =
        await fetch(
            "/query",
            {
                method: "POST",

                headers: {
                    "Content-Type":
                    "application/json"
                },

                body:
                JSON.stringify({
                    query
                })
            }
        );

    const data =
        await response.json();

    document
    .getElementById(
        "answer"
    )
    .innerText =
    JSON.stringify(
        data,
        null,
        2
    );
}

async function uploadFiles() {

    const files =
        document
        .getElementById(
            "fileInput"
        ).files;

    const formData =
        new FormData();

    for (
        let file of files
    ) {
        formData.append(
            "files",
            file
        );
    }

    const response =
        await fetch(
            "/upload",
            {
                method: "POST",
                body:
                formData
            }
        );

    const result =
        await response.json();

    document
    .getElementById(
        "uploadStatus"
    ).innerText =
    result.message;
}

