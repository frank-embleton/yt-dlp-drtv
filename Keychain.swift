import Foundation
import Security

let query: [String: Any] = [
    kSecClass as String: kSecClassGenericPassword,
    kSecAttrService as String: "com.github.frank-embleton.yt-dlp-drtv",
    kSecAttrAccount as String: "DRTV",
]

switch CommandLine.arguments.last {
case "read":
    var request = query
    request[kSecReturnData as String] = true
    var item: CFTypeRef?
    let status = SecItemCopyMatching(request as CFDictionary, &item)
    if status == errSecItemNotFound { exit(0) }
    guard status == errSecSuccess, let bytes = item as? Data else { exit(1) }
    FileHandle.standardOutput.write(bytes)
case "save":
    let data = FileHandle.standardInput.readDataToEndOfFile()
    guard !data.isEmpty else { exit(1) }
    let changes = [kSecValueData as String: data]
    let status = SecItemUpdate(query as CFDictionary, changes as CFDictionary)
    if status == errSecItemNotFound {
        let item = query.merging(changes) { _, value in value }
        guard SecItemAdd(item as CFDictionary, nil) == errSecSuccess else { exit(1) }
    } else if status != errSecSuccess { exit(1) }
case "logout":
    let status = SecItemDelete(query as CFDictionary)
    if status != errSecSuccess && status != errSecItemNotFound { exit(1) }
default:
    exit(2)
}
