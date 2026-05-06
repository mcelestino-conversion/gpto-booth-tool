import re
import logging

log = logging.getLogger(__name__)

CIA_LOGO_B64 = "PD94bWwgdmVyc2lvbj0iMS4wIiBlbmNvZGluZz0iVVRGLTgiPz4KPHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIxMzkiIGhlaWdodD0iMzciIHZpZXdCb3g9IjAgMCAxMzkgMzciIGZpbGw9Im5vbmUiPgogIDxnIGNsaXAtcGF0aD0idXJsKCNjbGlwMF83NzlfNzg4KSI+CiAgICA8cGF0aCBkPSJNMTE5LjczMiAyOC4xNjEzSDBWMjcuMjcxN0wxMTkuNzMyIDI0Ljk4MDhDMTIwLjUxNCAyNC45ODA4IDEyMS4wNzcgMjQuNzkzOSAxMjEuNDQ1IDI0LjQxNjJDMTIyLjAzMyAyMy44MTEgMTIyLjEzNCAyMi42MjQ5IDEyMi4xMjIgMjIuMjYzNFYxMy44MDI0TDEyNS45OSAxOS4wNzQ4TDEyNS45NyAyMi4xNDU2QzEyNS45ODYgMjIuNjQxMSAxMjUuOTcgMjQuNTYyNCAxMjQuMjQ0IDI2LjM4MjFDMTIzLjQ3NSAyNy4xOTA1IDEyMi4wNjkgMjguMTU3MiAxMTkuNzMyIDI4LjE1NzIiIGZpbGw9IiM1ODU5NUIiPjwvcGF0aD4KICAgIDxwYXRoIGQ9Ik0xMjUuOTUzIDE3LjUwMjhMMTIyLjE0NiAxMi4yMzA0VjcuNzIxN0gxMjUuOTMzTDEyNS45NTMgMTcuNTAyOFoiIGZpbGw9InVybCgjcGFpbnQwX2xpbmVhcl83NzlfNzg4KSI+PC9wYXRoPgogICAgPHBhdGggZD0iTTEzOC44NTggMy42NzYwM0MxMzcuNjkyIDIuNDg1ODkgMTM2LjUwNSAxLjMxNjA2IDEzNS4zMzggMC4xMjU5MkMxMzUuMTU2IC0wLjAzNjU1NyAxMzQuODQ4IC0wLjAzNjU1NyAxMzQuNjYyIDAuMTI1OTJDMTMzLjQ5NSAxLjMxNjA2IDEzMi4zMDkgMi40ODU4OSAxMzEuMTYyIDMuNjc2MDNDMTMwLjk3NiAzLjgzODUxIDEzMC45NzYgNC4xNDcyMiAxMzEuMTQyIDQuMzM0MDdDMTMxLjI0MyA0LjQ1NTkyIDEzMS4zNDUgNC41MDA2IDEzMS40OSA0LjUyMDkxSDEzMy4xMTlWMjIuNzgzM0gxMzYuOTA2VjQuNTE2ODVIMTM4LjUzNEMxMzguNjc2IDQuNDk2NTQgMTM4Ljc4MSA0LjQ1NTkyIDEzOC44ODIgNC4zM0MxMzkuMDQ0IDQuMTQ3MjIgMTM5LjA0NCAzLjgzODUxIDEzOC44NjIgMy42NzE5N0wxMzguODU4IDMuNjc2MDNaIiBmaWxsPSIjRDIxNDM3Ij48L3BhdGg+CiAgICA8cGF0aCBkPSJNMTMzLjExNSAxNi45ODY5VjIyLjc4MzNMMTIyLjEyMiA3LjcyMTdIMTI1Ljk3TDEzMy4xMTUgMTYuOTg2OVoiIGZpbGw9InVybCgjcGFpbnQxX2xpbmVhcl83NzlfNzg4KSI+PC9wYXRoPgogICAgPHBhdGggZD0iTTE4LjAxMjQgMTUuOTE0NkgxMy45NTM5QzE0LjE0ODMgMTkuOTE1NiAxNy40Njk3IDIzLjEyNDUgMjEuNjA5MiAyMy4zMDczVjE5LjQ5MzFDMTkuNzY2MyAxOS4zMzQ3IDE4LjI3MTcgMTcuOTA0OSAxOC4wMTI0IDE1LjkxNDZaIiBmaWxsPSJibGFjayI+PC9wYXRoPgogICAgPHBhdGggZD0iTTI1LjkyMyAxNS4xNzk0SDI5Ljk5NzhDMjkuODAzNCAxMS4xNzg0IDI2LjQ4MiA3Ljk2OTQ4IDIyLjM0MjQgNy43ODY3VjExLjU4NDZDMjQuMzAyOCAxMS43Nzk2IDI1Ljg1ODIgMTMuMzkyMSAyNS45MjMgMTUuMTc5NFoiIGZpbGw9IiMzMzMzMzMiPjwvcGF0aD4KICAgIDxwYXRoIGQ9Ik0yMS42MDkyIDExLjU4MDVWNy43ODY3QzE3LjQ2OTcgNy45NjU0MiAxNC4xNDgzIDExLjE3NDMgMTMuOTUzOSAxNS4xNzk0SDE3Ljk3MTlDMTguMDM2NyAxMy4zNzU5IDE5LjYyMDUgMTEuNzUxMSAyMS42MDUyIDExLjU4MDVIMjEuNjA5MloiIGZpbGw9IiMxQTFBMUEiPjwvcGF0aD4KICAgIDxwYXRoIGQ9Ik0yOS45ODk3IDE1LjkxNDZDMjguMTk1MyAxNS45OTU4IDI2LjU1NDkgMTYuNjQ1NyAyNS4yNTg3IDE3LjY4MTVDMjQuODA1MSAxOC4wNDMgMjQuNCAxOC40NTMzIDI0LjAzOTUgMTguOTAwMUMyMy4wNDcyIDIwLjEyNjggMjIuNDIzNCAyMS42NDYgMjIuMzQ2NCAyMy4zMDMySDIyLjM3MDdDMjYuNDk0MSAyMy4xMTIzIDI5Ljc5OTMgMTkuOTE1NiAzMC4wMDE4IDE1LjkzMDhWMTUuOTE0NkgyOS45OTM3SDI5Ljk4OTdaIiBmaWxsPSIjRDIxNDM3Ij48L3BhdGg+CiAgICA8cGF0aCBkPSJNMy4zMjE0MiAzNi43MjM4SDIuNjczMzRWMzEuNTI0NUgzLjMyMTQyVjM2LjcyMzhaIiBmaWxsPSIjNTg1OTVCIj48L3BhdGg+CiAgICA8cGF0aCBkPSJNNy4wOTI0MSAzMS4yNzY4TDEwLjk4NDkgMzUuMzY3MVYzMS41MjQ1SDExLjYzM1YzNi45MzkxTDcuNzQwNDggMzIuODQ4N1YzNi43MjM4SDcuMDkyNDFWMzEuMjc2OFoiIGZpbGw9IiM1ODU5NUIiPjwvcGF0aD4KICAgIDxwYXRoIGQ9Ik0xNi44MTM1IDM2LjcyMzhIMTYuMTY1NFYzMi4xMTc2SDE0LjkzNDFWMzEuNTI0NUgxOC4wNDA4VjMyLjExNzZIMTYuODA5NVYzNi43MjM4SDE2LjgxMzVaIiBmaWxsPSIjNTg1OTVCIj48L3BhdGg+CiAgICA8cGF0aCBkPSJNMjEuNDE0OSAzMS41MjQ1SDI0LjE5NzZWMzIuMTE3NkgyMi4wNTg5VjMzLjU3MTdIMjQuMTM2OFYzNC4xNjQ4SDIyLjA1ODlWMzYuMTMwOEgyNC4xOTc2VjM2LjcyMzhIMjEuNDE0OVYzMS41MjQ1WiIgZmlsbD0iIzU4NTk1QiI+PC9wYXRoPgogICAgPHBhdGggZD0iTTMxLjA4NzQgMzYuNzIzOEgzMC4zMDE2TDI4Ljc3NDUgMzQuNTIyMkgyOC41MDcyVjM2LjcyMzhIMjcuODU5MVYzMS41MjQ1SDI4LjY0NDlDMjkuMTA2NyAzMS41MjQ1IDI5LjYwMDggMzEuNTMyNyAzMC4wMTQgMzEuNzY0MkMzMC40NDc0IDMyLjAyMDEgMzAuNjk0NSAzMi41MDc1IDMwLjY5NDUgMzMuMDA3MUMzMC42OTQ1IDMzLjc1MDUgMzAuMjAwMyAzNC4zNzE5IDI5LjQ1MSAzNC40NjEzTDMxLjA4NzQgMzYuNzIzOFpNMjguNTA3MiAzMy45ODYxSDI4LjcxMzhDMjkuMzc0IDMzLjk4NjEgMzAuMDg2OSAzMy44NjAxIDMwLjA4NjkgMzMuMDM1NkMzMC4wODY5IDMyLjIxMSAyOS4zMTczIDMyLjEwNTQgMjguNjc3MyAzMi4xMDU0SDI4LjUwNzJWMzMuOTg2MVoiIGZpbGw9IiM1ODU5NUIiPjwvcGF0aD4KICAgIDxwYXRoIGQ9Ik0zNS4xOTQ1IDM1LjQxOTlMMzQuNjAzMiAzNi43MjM4SDMzLjkxMDVMMzYuMzg1NCAzMS4zMDUyTDM4Ljg2MDIgMzYuNzIzOEgzOC4xNjc2TDM3LjU3NjIgMzUuNDE5OUgzNS4xOTg2SDM1LjE5NDVaTTM2LjM4NTQgMzIuNzIyOEwzNS40NjU5IDM0LjgyNjlIMzcuMzA4OUwzNi4zODk0IDMyLjcyMjhIMzYuMzg1NFoiIGZpbGw9IiM1ODU5NUIiPjwvcGF0aD4KICAgIDxwYXRoIGQ9Ik00NS45MzI0IDMyLjUxOTdDNDUuNTU5OCAzMi4xOTA3IDQ1LjA1MzQgMzIuMDA3OSA0NC41NjMzIDMyLjAwNzlDNDMuNDAwOCAzMi4wMDc5IDQyLjUxMzggMzIuOTc4NyA0Mi41MTM4IDM0LjEzMjNDNDIuNTEzOCAzNS4yODU5IDQzLjM5MjggMzYuMjQwNCA0NC41NDcxIDM2LjI0MDRDNDUuMDU3NSAzNi4yNDA0IDQ1LjU0MzUgMzYuMDQ1NSA0NS45MjgzIDM1LjcwNDNWMzYuNDY3OUM0NS41MzE0IDM2LjcwMzUgNDUuMDIxIDM2LjgzMzUgNDQuNTY3NCAzNi44MzM1QzQzLjA4OSAzNi44MzM1IDQxLjg2NTcgMzUuNjU1NSA0MS44NjU3IDM0LjE1MjZDNDEuODY1NyAzMi42NDk3IDQzLjA5NzEgMzEuNDE0OSA0NC42MjQxIDMxLjQxNDlDNDUuMDc3NyAzMS40MTQ5IDQ1LjUzOTUgMzEuNTI0NSA0NS45MzI0IDMxLjc2ODNWMzIuNTE5N1oiIGZpbGw9IiM1ODU5NUIiPjwvcGF0aD4KICAgIDxwYXRoIGQ9Ik01MC45NTkgMzYuNzIzOEg1MC4zMTA5VjMyLjExNzZINDkuMDc5NlYzMS41MjQ1SDUyLjE4NjNWMzIuMTE3Nkg1MC45NTVWMzYuNzIzOEg1MC45NTlaIiBmaWxsPSIjNTg1OTVCIj48L3BhdGg+CiAgICA8cGF0aCBkPSJNNTYuMTg4MSAzNi43MjM4SDU1LjU0VjMxLjUyNDVINTYuMTg4MVYzNi43MjM4WiIgZmlsbD0iIzU4NTk1QiI+PC9wYXRoPgogICAgPHBhdGggZD0iTTYxLjczNzMgMzUuMzcxMkw2My4yNzY1IDMxLjUyNDVINjMuOTg1M0w2MS43MzczIDM3TDU5LjQ4MTIgMzEuNTI0NUg2MC4xOUw2MS43MzczIDM1LjM3MTJaIiBmaWxsPSIjNTg1OTVCIj48L3BhdGg+CiAgICA8cGF0aCBkPSJNNjcuMjkwNSAzMS41MjQ1SDcwLjA3MzJWMzIuMTE3Nkg2Ny45MzQ2VjMzLjU3MTdINzAuMDEyNFYzNC4xNjQ4SDY3LjkzNDZWMzYuMTMwOEg3MC4wNzMyVjM2LjcyMzhINjcuMjkwNVYzMS41MjQ1WiIgZmlsbD0iIzU4NTk1QiI+PC9wYXRoPgogICAgPHBhdGggZD0iTTc5LjMyMDQgMzUuNDE5OUw3OC43MjkgMzYuNzIzOEg3OC4wMzY0TDgwLjUxMTIgMzEuMzA1Mkw4Mi45ODYxIDM2LjcyMzhIODIuMjkzNEw4MS43MDIxIDM1LjQxOTlINzkuMzI0NEg3OS4zMjA0Wk04MC41MTEyIDMyLjcyMjhMNzkuNTkxOCAzNC44MjY5SDgxLjQzNDdMODAuNTE1MyAzMi43MjI4SDgwLjUxMTJaIiBmaWxsPSIjNTg1OTVCIj48L3BhdGg+CiAgICA8cGF0aCBkPSJNOTEuMDA2IDM0LjEwMzlWMzQuMzExQzkxLjAwNiAzNS43MzY3IDkwLjAwMTUgMzYuODMzNSA4OC41NTE0IDM2LjgzMzVDODcuMTAxNCAzNi44MzM1IDg1LjkzMDggMzUuNTc4MyA4NS45MzA4IDM0LjEzNjRDODUuOTMwOCAzMi42OTQ0IDg3LjEyNTcgMzEuNDE0OSA4OC42MjAzIDMxLjQxNDlDODkuNDI2MyAzMS40MTQ5IDkwLjIyMDIgMzEuNzgwNCA5MC43MzA2IDMyLjQyMjJMOTAuMjc2OSAzMi44NTY4Qzg5LjkwNDMgMzIuMzQ1IDg5LjI4MDUgMzIuMDA3OSA4OC42NDg3IDMyLjAwNzlDODcuNDg2MiAzMi4wMDc5IDg2LjU3ODkgMzIuOTUwMyA4Ni41Nzg5IDM0LjExNkM4Ni41Nzg5IDM1LjIwNDYgODcuNDc0IDM2LjI0MDQgODguNTkxOSAzNi4yNDA0Qzg5LjM5OCAzNi4yNDA0IDkwLjI2NDggMzUuNTQ1OCA5MC4yODkxIDM0LjY5NjlIODguOTQ4NFYzNC4xMDM5SDkxLjAwNloiIGZpbGw9IiM1ODU5NUIiPjwvcGF0aD4KICAgIDxwYXRoIGQ9Ik05NC41MDk2IDMxLjUyNDVIOTcuMjkyM1YzMi4xMTc2SDk1LjE1MzdWMzMuNTcxN0g5Ny4yMzE2VjM0LjE2NDhIOTUuMTUzN1YzNi4xMzA4SDk3LjI5MjNWMzYuNzIzOEg5NC41MDk2VjMxLjUyNDVaIiBmaWxsPSIjNTg1OTVCIj48L3BhdGg+CiAgICA8cGF0aCBkPSJNMTAwLjg5MyAzMS4yNzY4TDEwNC43ODYgMzUuMzY3MVYzMS41MjQ1SDEwNS40MzRWMzYuOTM5MUwxMDEuNTQxIDMyLjg0ODdWMzYuNzIzOEgxMDAuODk3VjMxLjI3NjhIMTAwLjg5M1oiIGZpbGw9IiM1ODU5NUIiPjwvcGF0aD4KICAgIDxwYXRoIGQ9Ik0xMTIuOTkyIDMyLjUxOTdDMTEyLjYxOSAzMi4xOTA3IDExMi4xMTMgMzIuMDA3OSAxMTEuNjIzIDMyLjAwNzlDMTEwLjQ2IDMyLjAwNzkgMTA5LjU3MyAzMi45Nzg3IDEwOS41NzMgMzQuMTMyM0MxMDkuNTczIDM1LjI4NTkgMTEwLjQ1MiAzNi4yNDA0IDExMS42MDcgMzYuMjQwNEMxMTIuMTE3IDM2LjI0MDQgMTEyLjYwMyAzNi4wNDU1IDExMi45ODggMzUuNzA0M1YzNi40Njc5QzExMi41OTEgMzYuNzAzNSAxMTIuMDgxIDM2LjgzMzUgMTExLjYyNyAzNi44MzM1QzExMC4xNDkgMzYuODMzNSAxMDguOTI1IDM1LjY1NTUgMTA4LjkyNSAzNC4xNTI2QzEwOC45MjUgMzIuNjQ5NyAxMTAuMTU3IDMxLjQxNDkgMTExLjY4NCAzMS40MTQ5QzExMi4xMzcgMzEuNDE0OSAxMTIuNTk5IDMxLjUyNDUgMTEyLjk4OCAzMS43NjgzVjMyLjUxOTdIMTEyLjk5MloiIGZpbGw9IiM1ODU5NUIiPjwvcGF0aD4KICAgIDxwYXRoIGQ9Ik0xMTYuMDkxIDMxLjUyNDVIMTE2LjgzMkwxMTguMTA0IDMzLjc0NjRMMTE5LjM3NiAzMS41MjQ1SDEyMC4xMTdMMTE4LjQyNCAzNC40NjEzVjM2LjcyMzhIMTE3Ljc3NlYzNC40NjEzTDExNi4wODMgMzEuNTI0NUgxMTYuMDkxWiIgZmlsbD0iIzU4NTk1QiI+PC9wYXRoPgogICAgPHBhdGggZD0iTTEyLjczNDcgMTMuMTUyNUMxMS45NjUxIDEyLjEwODYgMTAuNzEzNSAxMS41NTIxIDkuNDI1NDUgMTEuNTUyMUM3LjExNjY4IDExLjU1MjEgNS41NTcyNSAxMy4zMjcxIDUuNTU3MjUgMTUuNTg1NkM1LjU1NzI1IDE3Ljg0NCA3LjEzNjk0IDE5LjU0MTkgOS40ODIxNiAxOS41NDE5QzEwLjcxMzUgMTkuNTQxOSAxMS45NDQ4IDE4Ljk0NDggMTIuNzM0NyAxNy45OTg0VjIyLjUzNTVDMTEuNDgzMSAyMi45MjE0IDEwLjU3OTggMjMuMjA5OCA5LjQwNTIgMjMuMjA5OEM3LjM4NDAxIDIzLjIwOTggNS40NjAwNCAyMi40MzggMy45NTczMiAyMS4wNjkyQzIuMzYxNDMgMTkuNjIzMSAxLjYyODMgMTcuNzMwMyAxLjYyODMgMTUuNTY5M0MxLjYyODMgMTMuNTgzMSAyLjM3NzYzIDExLjY2OTkgMy43NjI4OSAxMC4yNDQyQzUuMTg4NjYgOC43Nzc4IDcuMjQ2MyA3Ljg4ODI0IDkuMjg3NzQgNy44ODgyNEMxMC40OTg4IDcuODg4MjQgMTEuNjE2OCA4LjE2MDM5IDEyLjczNDcgOC42MjM0NVYxMy4xNjA2VjEzLjE1MjVaIiBmaWxsPSIjMjMxRjIwIj48L3BhdGg+CiAgICA8cGF0aCBkPSJNMzEuNzUxNiA4LjI3MDA2SDM1LjUyMjZMNDIuNDMyNyAxNy4xNjk3SDQyLjQ2OTFWOC4yNzAwNkg0Ni4yNDAxVjIyLjgyMzlINDIuNDY5MUwzNS41NTkgMTMuOTA4SDM1LjUyMjZWMjIuODIzOUgzMS43NTE2VjguMjcwMDZaIiBmaWxsPSIjMjMxRjIwIj48L3BhdGg+CiAgICA8cGF0aCBkPSJNNTQuNzkwNyAxNy4xMDg4TDU4LjMxNDYgOC4yNzAwNkg2Mi40MTM3TDU2LjIxNjUgMjIuODIzOUg1My4yOTJMNDcuMTkyIDguMjcwMDZINTEuMjkxMUw1NC43OTQ3IDE3LjEwODhINTQuNzkwN1oiIGZpbGw9IiMyMzFGMjAiPjwvcGF0aD4KICAgIDxwYXRoIGQ9Ik02Ny4xMjg0IDExLjQ3NDlWMTMuOTA4SDcxLjM4MTRWMTcuMTEyOUg2Ny4xMjg0VjE5LjYyMzFINzEuNjEyM1YyMi44MjhINjMuMzU3NFY4LjI3MDA2SDcxLjYxMjNWMTEuNDc0OUg2Ny4xMjg0WiIgZmlsbD0iIzIzMUYyMCI+PC9wYXRoPgogICAgPHBhdGggZD0iTTg1LjUzMzcgMjIuODIzOUg4MC44MzkyTDc3LjI3ODkgMTcuMjI2Nkg3Ny4yNDI0VjIyLjgyMzlINzMuNDcxNFY4LjI3MDA2SDc5LjEwOTdDODEuOTc3NCA4LjI3MDA2IDg0LjE1MjUgOS42Mzg5MyA4NC4xNTI1IDEyLjc0NjNDODQuMTUyNSAxNC43NTI5IDgzLjAzNDYgMTYuNDkxNCA4MC45NzcgMTYuODU3TDg1LjUzNzggMjIuODE5OEw4NS41MzM3IDIyLjgyMzlaTTc3LjIzODQgMTQuNzkzNUg3Ny42MDI5Qzc4LjgzNDMgMTQuNzkzNSA4MC4yMTk1IDE0LjU2MiA4MC4yMTk1IDEyLjk3NzhDODAuMjE5NSAxMS4zOTM3IDc4LjgzNDMgMTEuMTYyMSA3Ny42MDI5IDExLjE2MjFINzcuMjM4NFYxNC43ODk0VjE0Ljc5MzVaIiBmaWxsPSIjMjMxRjIwIj48L3BhdGg+CiAgICA8cGF0aCBkPSJNOTQuNjE5MSAxMi4wMTUyQzkzLjkyNjQgMTEuNDM0MyA5My4wMzk0IDExLjA0ODQgOTIuMTE1OSAxMS4wNDg0QzkxLjQyMzIgMTEuMDQ4NCA5MC40OTk3IDExLjQ1NDYgOTAuNDk5NyAxMi4yNjI5QzkwLjQ5OTcgMTMuMDcxMiA5MS41MjA0IDEzLjQ0MDkgOTIuMTcyNiAxMy42NTIxTDkzLjEzNjYgMTMuOTQwNUM5NS4xNTc4IDE0LjUzNzYgOTYuNzE3MiAxNS41NjEyIDk2LjcxNzIgMTcuOTE3MUM5Ni43MTcyIDE5LjM2MzIgOTYuMzY4OSAyMC44NDk4IDk1LjIxNDUgMjEuODM2OUM5NC4wODAzIDIyLjgwMzYgOTIuNTU3NCAyMy4yMDU3IDkxLjA5NTEgMjMuMjA1N0M4OS4yNjg0IDIzLjIwNTcgODcuNDc4MSAyMi41ODgzIDg1Ljk5NTYgMjEuNTQ0NEw4Ny42MTE3IDE4LjQ5MzlDODguNTU1NSAxOS4zMjI1IDg5LjY2OTQgMjAuMDAwOSA5MC45NjE1IDIwLjAwMDlDOTEuODQ4NSAyMC4wMDA5IDkyLjc4ODIgMTkuNTU4MSA5Mi43ODgyIDE4LjUzNDVDOTIuNzg4MiAxNy41MTA5IDkxLjMwNTggMTcuMTA0NyA5MC40OTk3IDE2Ljg3MzJDODguMTM0MyAxNi4xOTg5IDg2LjU3NDggMTUuNTgxNSA4Ni41NzQ4IDEyLjc2MjVDODYuNTc0OCA5Ljk0MzU3IDg4LjY3MyA3Ljg4MDEyIDkxLjU3NzIgNy44ODAxMkM5My4wMzk0IDcuODgwMTIgOTQuODI5NyA4LjM0MzE4IDk2LjExNzcgOS4wNzgzOUw5NC42MTUgMTIuMDExMUw5NC42MTkxIDEyLjAxNTJaIiBmaWxsPSIjMjMxRjIwIj48L3BhdGg+CiAgICA8cGF0aCBkPSJNMTAyLjI3OCAyMi44MjM5SDk4LjUwNzRWOC4yNzAwNkgxMDIuMjc4VjIyLjgyMzlaIiBmaWxsPSIjMjMxRjIwIj48L3BhdGg+CiAgICA8cGF0aCBkPSJNMTIwLjE5OCAxNS4yNzY5QzEyMC4xOTggMTkuOTg0NiAxMTYuODI4IDIzLjMwNzMgMTEyLjE3NCAyMy4zMDczQzEwNy41MiAyMy4zMDczIDEwNC4xNSAxOS45ODg3IDEwNC4xNSAxNS4yNzY5QzEwNC4xNSAxMC44Nzc4IDEwNy45OTggNy43ODY3IDExMi4xNzQgNy43ODY3QzExNi4zNSA3Ljc4NjcgMTIwLjE5OCAxMC44NzM4IDEyMC4xOTggMTUuMjc2OVpNMTA4LjA3MSAxNS4yOTcyQzEwOC4wNzEgMTcuODA3NCAxMDkuOTE4IDE5LjYzOTQgMTEyLjE3IDE5LjYzOTRDMTE0LjQyMiAxOS42Mzk0IDExNi4yNjkgMTcuODA3NCAxMTYuMjY5IDE1LjI5NzJDMTE2LjI2OSAxMy4yOTA2IDExNC40MjIgMTEuNDU0NiAxMTIuMTcgMTEuNDU0NkMxMDkuOTE4IDExLjQ1NDYgMTA4LjA3MSAxMy4yODY1IDEwOC4wNzEgMTUuMjk3MloiIGZpbGw9IiMyMzFGMjAiPjwvcGF0aD4KICAgIDxwYXRoIGQ9Ik0xMjcuNjI2IDMyLjAwNzlDMTI3LjYyNiAzMi41ODg4IDEyNy40MjQgMzMuMDg0MyAxMjcuMDE5IDMzLjQ5NDZDMTI2LjYxNCAzMy45MDQ4IDEyNi4xMjQgMzQuMTA3OSAxMjUuNTQ4IDM0LjEwNzlDMTI0Ljk3MyAzNC4xMDc5IDEyNC40NzkgMzMuOTA0OCAxMjQuMDc0IDMzLjQ5NDZDMTIzLjY2OSAzMy4wODQzIDEyMy40NjYgMzIuNTg4OCAxMjMuNDY2IDMyLjAwNzlDMTIzLjQ2NiAzMS42ODMgMTIzLjUzMSAzMS4zOTA1IDEyMy42NjUgMzEuMTIyNEMxMjMuNzk5IDMwLjgzODEgMTIzLjk4NSAzMC41OTg0IDEyNC4yMiAzMC40MDM0QzEyNC42MDkgMzAuMDgyNiAxMjUuMDQyIDI5LjkyMDEgMTI1LjUyOCAyOS45MjAxQzEyNS44NDggMjkuOTIwMSAxMjYuMTQgMjkuOTgxIDEyNi4zOTkgMzAuMTAyOUMxMjYuNzY4IDMwLjI2NTMgMTI3LjA2MyAzMC41MjEyIDEyNy4yOSAzMC44NzA2QzEyNy41MTcgMzEuMjI0IDEyNy42MyAzMS42MDE3IDEyNy42MyAzMi4wMDc5SDEyNy42MjZaTTEyNS41MzIgMzAuMjIwN0MxMjUuMDU4IDMwLjIyMDcgMTI0LjY0OSAzMC4zOTUzIDEyNC4zMDkgMzAuNzQ4N0MxMjMuOTY5IDMxLjEwMjEgMTIzLjc5OSAzMS41MjA1IDEyMy43OTkgMzIuMDAzOEMxMjMuNzk5IDMyLjQ4NzIgMTIzLjk2OSAzMi45MjE4IDEyNC4zMDkgMzMuMjc1MkMxMjQuNjQ5IDMzLjYyNDUgMTI1LjA2MiAzMy44MDMzIDEyNS41NDQgMzMuODAzM0MxMjYuMDI2IDMzLjgwMzMgMTI2LjQzNSAzMy42Mjg2IDEyNi43NzYgMzMuMjc5M0MxMjcuMTE2IDMyLjkzIDEyNy4yODYgMzIuNTAzNSAxMjcuMjg2IDMyLjAwNzlDMTI3LjI4NiAzMS43NDM5IDEyNy4yMjEgMzEuNDY3NyAxMjcuMDg4IDMxLjE4MzNDMTI2Ljk1NCAzMC45MTkzIDEyNi43OCAzMC43MDgxIDEyNi41NjEgMzAuNTQ5N0MxMjYuMjUzIDMwLjMzMDMgMTI1LjkwOSAzMC4yMjA3IDEyNS41MjggMzAuMjIwN0gxMjUuNTMyWk0xMjUuNzUxIDMyLjIxMUwxMjYuNTMzIDMzLjIxODRIMTI1Ljk3TDEyNS4yNTcgMzIuMjU5N1YzMy4yMTg0SDEyNC43OTVWMzAuODA1NkgxMjUuMjc3QzEyNS42MTMgMzAuODA1NiAxMjUuODYgMzAuODY2NSAxMjYuMDE0IDMwLjk4NDNDMTI2LjE4NCAzMS4xMjI0IDEyNi4yNzMgMzEuMzA1MiAxMjYuMjczIDMxLjUyODZDMTI2LjI3MyAzMS42Nzg5IDEyNi4yMjkgMzEuODIxMSAxMjYuMTM2IDMxLjk0N0MxMjYuMDQzIDMyLjA3MjkgMTI1LjkyNSAzMi4xNTQxIDEyNS43ODMgMzIuMTk4OEwxMjUuNzUxIDMyLjIxMVpNMTI1LjI1MyAzMS44Nzc5SDEyNS4zM0MxMjUuNjU4IDMxLjg3NzkgMTI1LjgyNCAzMS43NjQyIDEyNS44MjQgMzEuNTM2N0MxMjUuODI0IDMxLjMyNTUgMTI1LjY2NiAzMS4yMTk5IDEyNS4zNDYgMzEuMjE5OUgxMjUuMjUzVjMxLjg3NzlaIiBmaWxsPSIjMjMxRjIwIj48L3BhdGg+CiAgPC9nPgogIDxkZWZzPgogICAgPGxpbmVhckdyYWRpZW50IGlkPSJwYWludDBfbGluZWFyXzc3OV83ODgiIHgxPSIxMjQuMDUiIHkxPSIxNy41MDI4IiB4Mj0iMTI0LjA1IiB5Mj0iNy43MjE3IiBncmFkaWVudFVuaXRzPSJ1c2VyU3BhY2VPblVzZSI+CiAgICAgIDxzdG9wIHN0b3AtY29sb3I9IiNEMjE0MzciPjwvc3RvcD4KICAgICAgPHN0b3Agb2Zmc2V0PSIxIiBzdG9wLWNvbG9yPSIjOEYxQzIwIj48L3N0b3A+CiAgICA8L2xpbmVhckdyYWRpZW50PgogICAgPGxpbmVhckdyYWRpZW50IGlkPSJwYWludDFfbGluZWFyXzc3OV83ODgiIHgxPSIxMjIuMTIyIiB5MT0iMTUuMjUyNSIgeDI9IjEzMy4xMTUiIHkyPSIxNS4yNTI1IiBncmFkaWVudFVuaXRzPSJ1c2VyU3BhY2VPblVzZSI+CiAgICAgIDxzdG9wIG9mZnNldD0iMC41IiBzdG9wLWNvbG9yPSIjRDIxNDM3Ij48L3N0b3A+CiAgICAgIDxzdG9wIG9mZnNldD0iMC42MiIgc3RvcC1jb2xvcj0iI0M2MTUzMiI+PC9zdG9wPgogICAgICA8c3RvcCBvZmZzZXQ9IjAuODUiIHN0b3AtY29sb3I9IiNBNjE5MjciPjwvc3RvcD4KICAgICAgPHN0b3Agb2Zmc2V0PSIxIiBzdG9wLWNvbG9yPSIjOEYxQzIwIj48L3N0b3A+CiAgICA8L2xpbmVhckdyYWRpZW50PgogICAgPGNsaXBQYXRoIGlkPSJjbGlwMF83NzlfNzg4Ij4KICAgICAgPHJlY3Qgd2lkdGg9IjEzOSIgaGVpZ2h0PSIzNyIgZmlsbD0id2hpdGUiPjwvcmVjdD4KICAgIDwvY2xpcFBhdGg+CiAgPC9kZWZzPgo8L3N2Zz4K"


def extract_scores(appraisal_text: str) -> dict:
    """
    Regex-only parser. Extracts the five pillar scores and weighted total
    from the appraisal output and returns them as a dict.

    Handles three formats the model produces:
      1. Pipe-wrapped Markdown table:  | Technical Readiness | 20% | 75 |
      2. Simple GFM table (no outer pipes):  Technical Readiness | 20% | 75
      3. Numbered-list inline:  Score: 75  or  Score: 75/100

    Returns a dict with keys:
        technical_score, ai_search_score, intent_score,
        authority_score, growth_score, score_total
    Values are int or None.
    """

    def _score_for_label(label):
        """
        Try three strategies in order. Return (int_score, raw_match_str) or (None, None).
        """
        escaped = re.escape(label)

        # Strategy 1: pipe-wrapped table  | Label | 20% | NN |
        m = re.search(
            r'\|\s*' + escaped + r'\s*\|\s*20%\s*\|\s*(\d+)\s*\|',
            appraisal_text, re.IGNORECASE
        )
        if m:
            return int(m.group(1)), m.group(0)

        # Strategy 2: simple GFM table  Label | 20% | NN  (line start, optional trailing pipe)
        m = re.search(
            r'^\s*' + escaped + r'\s*\|\s*20%\s*\|\s*(\d+)',
            appraisal_text, re.IGNORECASE | re.MULTILINE
        )
        if m:
            return int(m.group(1)), m.group(0)

        # Strategy 3: numbered-list inline  "Label\n   - Score: NN"  or  "Score: NN/100"
        # Allow "Score: NN." or "Score: NN/100" or "Score: NN " — stop at non-digit
        m = re.search(
            escaped + r'[^\n]{0,10}\n.*?[-\*]\s*Score:\s*(\d+)',
            appraisal_text, re.IGNORECASE | re.DOTALL
        )
        if m:
            span = appraisal_text[m.start(): m.start() + 300]
            m2 = re.search(
                escaped + r'[^\n]{0,10}\n.*?[-\*]\s*Score:\s*(\d+)',
                span, re.IGNORECASE | re.DOTALL
            )
            if m2:
                return int(m2.group(1)), m2.group(0)

        return None, None

    technical_score,  technical_raw  = _score_for_label('Technical Readiness')
    ai_search_score,  ai_raw         = _score_for_label('AI & Search Signal Clarity')
    intent_score,     intent_raw     = _score_for_label('Intent Capture and Intent Alignment')
    authority_score,  authority_raw  = _score_for_label('Content Authority Signals')
    growth_score,     growth_raw     = _score_for_label('Growth Readiness')

    # Weighted total: find "GPTO Recruiting Score" then grab the first "NN / 100"
    score_total = None
    total_raw   = None
    m = re.search(
        r'GPTO Recruiting Score.*?[\-\*\–]?\s*(\d+)\s*/\s*100',
        appraisal_text, re.IGNORECASE | re.DOTALL
    )
    if m:
        score_total = int(m.group(1))
        total_raw   = m.group(0)[-120:]

    return {
        'technical_score': technical_score,
        'ai_search_score': ai_search_score,
        'intent_score':    intent_score,
        'authority_score': authority_score,
        'growth_score':    growth_score,
        'score_total':     score_total,
        '_debug': {
            'technical_raw':  technical_raw,
            'ai_raw':         ai_raw,
            'intent_raw':     intent_raw,
            'authority_raw':  authority_raw,
            'growth_raw':     growth_raw,
            'total_raw':      total_raw,
        },
    }


def _count_meaningful_sentences(text):
    segments = re.split(r'[.!?]', text)
    return sum(1 for s in segments if len(s.split()) >= 8)


def run_prompt(
    prompt_text: str,
    prompt_name: str,
    temperature: float = 0.3,
    max_tokens: int = 8000,
) -> str:
    """
    Calls the OpenAI API with the fully constructed prompt input.
    prompt_text is the full input (prompt + carrier context + site content).
    prompt_name is used only for error messages.
    """
    import os
    from openai import OpenAI

    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError(
            f"OPENAI_API_KEY environment variable is not set "
            f"(step: {prompt_name})"
        )

    client = OpenAI(api_key=api_key)

    try:
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "user", "content": prompt_text}],
            temperature=temperature,
            max_tokens=max_tokens,
        )
        return response.choices[0].message.content
    except Exception as exc:
        raise RuntimeError(
            f"OpenAI API call failed at step '{prompt_name}': {exc}"
        ) from exc


def _build_carrier_context(carrier) -> str:
    """Build the carrier metadata block, including only fields that have values."""
    lines = []
    if carrier.company_name:
        lines.append(f"Company name: {carrier.company_name}")
    if carrier.website_url:
        lines.append(f"Website URL: {carrier.website_url}")
    if carrier.recruiting_focus:
        lines.append(f"Recruiting focus: {carrier.recruiting_focus}")
    if carrier.audience_type:
        lines.append(f"Audience type: {carrier.audience_type}")
    if carrier.geography:
        lines.append(f"Geography: {carrier.geography}")
    if carrier.notes:
        lines.append(f"Notes: {carrier.notes}")
    return "\n".join(lines)


def run_appraisal_chain(carrier_id, skip_fetch=False):
    """
    Stage 3. Loads prompts from disk, chains them sequentially, and saves
    each output to the database before running the next step.
    Stage 5 will replace run_prompt() with real OpenAI calls.
    """
    import json
    from models import db, Carrier
    from site_fetcher import fetch_site_content
    from prompts import load_prompt

    carrier = db.session.get(Carrier, carrier_id)
    if not carrier:
        return

    if not skip_fetch:
        fetch_result = fetch_site_content(carrier.website_url)

        carrier.fetch_status = fetch_result["status"]
        carrier.fetched_site_content = fetch_result["content"]
        carrier.fetched_pages = json.dumps(fetch_result["fetched_pages"])
        carrier.fetch_error_message = fetch_result["error_message"]
        if fetch_result["domain"]:
            carrier.domain = fetch_result["domain"]

        if fetch_result["status"] != "success":
            carrier.appraisal_status = "awaiting_manual_input"
            carrier.proposal_status = "skipped"
            carrier.deck_status = "skipped"
            carrier.content_source = "failed"
            db.session.commit()
            return

        content = fetch_result["content"]
        char_count = len(content)
        sentence_count = _count_meaningful_sentences(content)

        if char_count < 3000:
            carrier.fetch_status = "insufficient_content"
            carrier.fetch_error_message = (
                f"Auto-fetch returned only {char_count} characters of content — "
                "likely a JavaScript-rendered site. Paste the recruiting page "
                "content manually below to proceed."
            )
            carrier.appraisal_status = "awaiting_manual_input"
            carrier.proposal_status = "skipped"
            carrier.deck_status = "skipped"
            carrier.content_source = "failed"
            db.session.commit()
            return

        if sentence_count < 10:
            carrier.fetch_status = "insufficient_content"
            carrier.fetch_error_message = (
                f"Auto-fetch returned {char_count} characters but only "
                f"{sentence_count} meaningful sentences — content appears to be "
                "mostly navigation rather than driver-facing copy. Paste the "
                "recruiting page content manually below to proceed."
            )
            carrier.appraisal_status = "awaiting_manual_input"
            carrier.proposal_status = "skipped"
            carrier.deck_status = "skipped"
            carrier.content_source = "failed"
            db.session.commit()
            return

        carrier.content_source = "auto_fetched"

    site_content = carrier.fetched_site_content or ""
    carrier_context = _build_carrier_context(carrier)

    # ------------------------------------------------------------------ #
    # STEP 1 — Appraisal                                                  #
    # ------------------------------------------------------------------ #
    appraisal_text = None
    try:
        prompt_01 = load_prompt("01_appraisal.txt")
        print(f"[chain] 01_appraisal.txt loaded — first 100 chars: {prompt_01[:100]!r}")

        appraisal_input = (
            prompt_01
            + "\n\n--- CARRIER CONTEXT ---\n"
            + carrier_context
            + "\n\n--- FETCHED SITE CONTENT ---\n"
            + site_content
        )

        appraisal_text = run_prompt(appraisal_input, "appraisal")

        carrier.appraisal_text = appraisal_text
        carrier.appraisal_status = "complete"
        db.session.commit()

        # Extract and persist pillar scores (regex only, no LLM)
        scores = extract_scores(appraisal_text)
        if scores.get('technical_score') is not None:
            carrier.technical_score = scores['technical_score']
        if scores.get('ai_search_score') is not None:
            carrier.ai_search_score = scores['ai_search_score']
        if scores.get('intent_score') is not None:
            carrier.intent_score = scores['intent_score']
        if scores.get('authority_score') is not None:
            carrier.authority_score = scores['authority_score']
        if scores.get('growth_score') is not None:
            carrier.growth_score = scores['growth_score']
        if scores.get('score_total') is not None:
            carrier.score_total = scores['score_total']
        db.session.commit()

    except Exception as exc:
        log.error("[chain] Step 1 (appraisal) failed: %s", exc)
        carrier.appraisal_text = f"FAILED: {exc}"
        carrier.appraisal_status = "failed"
        carrier.proposal_status = "skipped"
        carrier.deck_status = "skipped"
        db.session.commit()
        return

    # ------------------------------------------------------------------ #
    # STEP 2 — Proposal                                                   #
    # ------------------------------------------------------------------ #
    proposal_text = None
    try:
        prompt_02 = load_prompt("02_proposal.txt")
        print(f"[chain] 02_proposal.txt loaded — first 100 chars: {prompt_02[:100]!r}")

        proposal_input = (
            prompt_02
            + "\n\n--- APPRAISAL TO CONVERT ---\n"
            + appraisal_text
        )

        proposal_text = run_prompt(proposal_input, "proposal")

        carrier.proposal_text = proposal_text
        carrier.proposal_status = "complete"
        db.session.commit()

    except Exception as exc:
        log.error("[chain] Step 2 (proposal) failed: %s", exc)
        carrier.proposal_text = f"FAILED: {exc}"
        carrier.proposal_status = "failed"
        carrier.deck_status = "skipped"
        db.session.commit()
        return

    # ------------------------------------------------------------------ #
    # STEP 3 — Deck                                                       #
    # ------------------------------------------------------------------ #
    deck_text = None
    try:
        prompt_03 = load_prompt("03_deck.txt")
        print(f"[chain] 03_deck.txt loaded — first 100 chars: {prompt_03[:100]!r}")

        deck_input = (
            prompt_03
            + "\n\n--- SOURCE MATERIAL TO CONVERT ---\n"
            + proposal_text
        )

        deck_text = run_prompt(deck_input, "deck")

        carrier.deck_text = deck_text
        carrier.deck_status = "complete"
        db.session.commit()

    except Exception as exc:
        log.error("[chain] Step 3 (deck) failed: %s", exc)
        carrier.deck_text = f"FAILED: {exc}"
        carrier.deck_status = "failed"
        db.session.commit()
        return

    # ------------------------------------------------------------------ #
    # STEP 4 — Gamma Deck Generation                                      #
    # ------------------------------------------------------------------ #
    try:
        from gamma_client import generate_gamma_deck
        print("[chain] Starting Gamma deck generation...")
        carrier.gamma_status = "pending"
        db.session.commit()

        gamma_result = generate_gamma_deck(deck_text)

        carrier.gamma_generation_id = gamma_result.get("generation_id")
        carrier.gamma_deck_url      = gamma_result.get("gamma_url")
        carrier.gamma_pdf_url       = gamma_result.get("pdf_url")
        carrier.gamma_status        = gamma_result.get("status", "failed")
        db.session.commit()

        if gamma_result.get("status") == "failed":
            log.error("[chain] Gamma generation failed: %s", gamma_result.get("error_message"))
        else:
            print(f"[chain] Gamma complete — url: {gamma_result.get('gamma_url')}")

    except Exception as exc:
        log.error("[chain] Step 4 (gamma) exception: %s", exc)
        carrier.gamma_status = "failed"
        try:
            db.session.commit()
        except Exception:
            pass
    # Chain continues regardless of Gamma outcome

    # ------------------------------------------------------------------ #
    # STEP 5 — Package Snapshot                                           #
    # ------------------------------------------------------------------ #
    try:
        prompt_05 = load_prompt("05_snapshot.txt")
        print(f"[chain] 05_snapshot.txt loaded — first 100 chars: {prompt_05[:100]!r}")
        carrier.snapshot_status = "pending"
        db.session.commit()

        score_total     = carrier.score_total     or 0
        technical_score = carrier.technical_score or 0
        ai_search_score = carrier.ai_search_score or 0
        intent_score    = carrier.intent_score    or 0
        authority_score = carrier.authority_score or 0
        growth_score    = carrier.growth_score    or 0

        snapshot_input = (
            prompt_05
            + "\n\n--- PROPOSAL TO CONVERT ---\n"
            + proposal_text
            + "\n\n--- SCORE DATA ---\n"
            + "Total: "     + str(score_total)
            + "\nTechnical: " + str(technical_score)
            + "\nAI Search: " + str(ai_search_score)
            + "\nIntent: "    + str(intent_score)
            + "\nAuthority: " + str(authority_score)
            + "\nGrowth: "    + str(growth_score)
        )

        snapshot_html = run_prompt(snapshot_input, "snapshot", temperature=0.2, max_tokens=16000)
        # Strip markdown code fences the model sometimes wraps the HTML in
        snapshot_html = snapshot_html.strip()
        if snapshot_html.startswith("```"):
            snapshot_html = re.sub(r'^```[a-z]*\n?', '', snapshot_html)
            snapshot_html = re.sub(r'\n?```$', '', snapshot_html).strip()
        # Substitute logo placeholder with the actual base64 data URI
        logo_data_uri = f"data:image/svg+xml;base64,{CIA_LOGO_B64}"
        snapshot_html = snapshot_html.replace("{{LOGO_URL}}", logo_data_uri)
        carrier.snapshot_html   = snapshot_html
        carrier.snapshot_status = "complete"
        db.session.commit()
        print("[chain] Snapshot complete")

    except Exception as exc:
        log.error("[chain] Step 5 (snapshot) failed: %s", exc)
        carrier.snapshot_status = "failed"
        try:
            db.session.commit()
        except Exception:
            pass
    # Chain continues regardless of snapshot outcome

    # ------------------------------------------------------------------ #
    # STEP 6 — Teaser                                                     #
    # ------------------------------------------------------------------ #
    try:
        prompt_04 = load_prompt("04_teaser.txt")
        print(f"[chain] 04_teaser.txt loaded — first 100 chars: {prompt_04[:100]!r}")

        company_name = carrier.company_name or carrier.domain or carrier.website_url

        teaser_input = (
            prompt_04
            + "\n\n--- COMPANY NAME ---\n"
            + company_name
            + "\n\n--- APPRAISAL ---\n"
            + appraisal_text
            + "\n\n--- PROPOSAL ---\n"
            + proposal_text
        )

        teaser_raw = run_prompt(teaser_input, "teaser")

        carrier.teaser_subject_1 = teaser_raw
        db.session.commit()

    except Exception as exc:
        log.error("[chain] Step 4 (teaser) failed: %s", exc)
        carrier.teaser_subject_1 = f"FAILED: {exc}"
        db.session.commit()
        return


# ------------------------------------------------------------------ #
# STANDALONE — Regenerate Snapshot Only                               #
# ------------------------------------------------------------------ #
def regenerate_snapshot_only(carrier_id: str) -> None:
    """Re-run Step 5 (Package Snapshot) using stored carrier data.

    Loads the prompt fresh from disk each call so prompt edits take
    effect immediately without restarting the server.
    Does NOT re-fetch website content or re-run any other chain step.
    """
    from app import db
    from models import Carrier

    carrier = db.session.get(Carrier, carrier_id)
    if not carrier:
        raise ValueError(f"Carrier {carrier_id!r} not found")

    proposal_text = carrier.proposal_text or ""
    if not proposal_text.strip():
        raise ValueError("No stored proposal text — run the full chain first")

    try:
        prompt_05 = load_prompt("05_snapshot.txt")
        log.info("[regen-snapshot] 05_snapshot.txt loaded — first 100 chars: %r", prompt_05[:100])
        carrier.snapshot_status = "pending"
        db.session.commit()

        score_total     = carrier.score_total     or 0
        technical_score = carrier.technical_score or 0
        ai_search_score = carrier.ai_search_score or 0
        intent_score    = carrier.intent_score    or 0
        authority_score = carrier.authority_score or 0
        growth_score    = carrier.growth_score    or 0

        snapshot_input = (
            prompt_05
            + "\n\n--- PROPOSAL TO CONVERT ---\n"
            + proposal_text
            + "\n\n--- SCORE DATA ---\n"
            + "Total: "       + str(score_total)
            + "\nTechnical: " + str(technical_score)
            + "\nAI Search: " + str(ai_search_score)
            + "\nIntent: "    + str(intent_score)
            + "\nAuthority: " + str(authority_score)
            + "\nGrowth: "    + str(growth_score)
        )

        snapshot_html = run_prompt(snapshot_input, "snapshot", temperature=0.2, max_tokens=16000)
        snapshot_html = snapshot_html.strip()
        if snapshot_html.startswith("```"):
            snapshot_html = re.sub(r'^```[a-z]*\n?', '', snapshot_html)
            snapshot_html = re.sub(r'\n?```$', '', snapshot_html).strip()
        logo_data_uri = f"data:image/svg+xml;base64,{CIA_LOGO_B64}"
        snapshot_html = snapshot_html.replace("{{LOGO_URL}}", logo_data_uri)

        carrier.snapshot_html   = snapshot_html
        carrier.snapshot_status = "complete"
        db.session.commit()
        log.info("[regen-snapshot] Snapshot regenerated for carrier %s", carrier_id)

    except Exception as exc:
        log.error("[regen-snapshot] Failed for carrier %s: %s", carrier_id, exc)
        carrier.snapshot_status = "failed"
        try:
            db.session.commit()
        except Exception:
            pass
        raise
