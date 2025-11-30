import axios from "axios"

let root_url = "http://localhost:5001/"
// let root_url = "http://192.168.31.18:5001/"  // Uncomment and modify for remote access

if (process.env.NODE_ENV === "production") {
    root_url = window.location.origin + "/"
}

function getHttp() {

    return axios.create({
        baseURL: root_url,
        timeout: parseInt(200 * 1000), //200s
        Accept: 'application/json',
        'Content-Type': 'application/json',
        headers: {}
    });
}

export default {
    getHttp, root_url
}