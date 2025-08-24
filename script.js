document.getElementById('stego-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const mode = document.querySelector('input[name="mode"]:checked').value;
    const imageFile = document.getElementById('image').files[0];
    const message = document.getElementById('message').value;
    const password = document.getElementById('password').value;
    const outputDiv = document.getElementById('output');
    const downloadBtn = document.getElementById('download-message');
    
    // Clear previous output and hide download button
    outputDiv.textContent = "";
    downloadBtn.style.display = 'none';
    
    // Input validation
    if (!imageFile) {
        outputDiv.textContent = "Error: Please select an image file";
        return;
    }
    
    if (imageFile.size > 5 * 1024 * 1024) {
        outputDiv.textContent = "Error: Image file is too large (max 5MB)";
        return;
    }
    
    const validTypes = ['image/jpeg', 'image/png'];
    if (!validTypes.includes(imageFile.type)) {
        outputDiv.textContent = "Error: Only JPG/PNG images are supported";
        return;
    }
    
    if (mode === 'encode' && !message.trim()) {
        outputDiv.textContent = "Error: Please enter a message to encode";
        return;
    }
    
    // Sanitize inputs to prevent XSS
    const sanitize = (str) => {
        const div = document.createElement('div');
        div.textContent = str;
        return div.innerHTML;
    };
    
    const sanitizedMessage = sanitize(message);
    const sanitizedPassword = sanitize(password);
    
    const formData = new FormData();
    formData.append('image', imageFile);
    formData.append('password', sanitizedPassword);
    
    if (mode === 'encode') {
        formData.append('message', sanitizedMessage);
    }
    
    try {
        outputDiv.textContent = "Processing...";
        
        const response = await fetch(`/${mode}`, {
            method: 'POST',
            body: formData
        });

        if (!response.ok) {
            const errorData = await response.json();
            let errorMsg = `Error: ${errorData.error}`;
            if (errorData.password_used) {
                errorMsg += `\nPassword used: ${errorData.password_used}`;
            }
            throw new Error(errorMsg);
        }
        
        if (mode === 'encode') {
            const blob = await response.blob();
            const originalName = imageFile.name.replace(/\.[^/.]+$/, "");
            const ext = imageFile.type === 'image/jpeg' ? 'jpg' : 'png';
            const newName = originalName.endsWith('_steg') ? 
                `${originalName}.${ext}` : 
                `${originalName}_steg.${ext}`;
                
            const url = URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = newName;
            a.click();
            outputDiv.textContent = `Image saved as ${newName}!`;
        } else {
            const text = await response.text();
            outputDiv.innerHTML = `<strong>Decoded message:</strong><br><pre>${sanitize(text)}</pre>`;
            
            // Show download button for decoded message
            downloadBtn.style.display = 'block';
            downloadBtn.onclick = () => {
                const blob = new Blob([text], { type: 'text/plain' });
                const url = URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.href = url;
                a.download = 'decoded_message.txt';
                a.click();
            };
        }
    } catch (err) {
        outputDiv.textContent = err.message;
    }
});

document.querySelectorAll('input[name="mode"]').forEach(radio => {
    radio.addEventListener('change', (e) => {
        document.getElementById('message-group').style.display = 
            e.target.value === 'encode' ? 'block' : 'none';
    });
});