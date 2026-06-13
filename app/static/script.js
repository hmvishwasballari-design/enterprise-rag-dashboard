javascript
async function uploadFiles() {

    const files =
        document.getElementById(
            "fileInput"
        ).files;

    const formData =
        new FormData();

    for (let file of files) {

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
                body: formData
            }
        );

    const data =
        await response.json();

    document
    .getElementById(
        "uploadStatus"
    ).innerText =
    data.message;
}

async function askQuestion() {

    const query =
        document.getElementById(
            "query"
        ).value;

    const loader =
        document.getElementById(
            "loader"
        );

    loader.classList.remove(
        "hidden"
    );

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

    loader.classList.add(
        "hidden"
    );

    document
    .getElementById(
        "answer"
    ).innerText =
        data.answer ||
        data.error ||
        "No response";
}

