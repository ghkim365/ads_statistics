/**
 * Google Ads Script - 구글 광고 일별 성과 수집 & 데이터 자동 정렬/중복 제거
 * 
 * [수정 내역 및 특징]
 * 1. 덮어쓰기(Upsert) 적용: 기존에 해당 날짜+캠페인ID 행이 있으면 전체 지표(노출/클릭/광고비/전환/매출액)를 갱신
 * 2. 중복 방지: 동일한 날짜 데이터가 중복으로 쌓이지 않음
 * 3. 자동 정렬: 수집 완료 후 1열(날짜) 오름차순으로 자동 정렬하여 날짜가 섞이는 문제 해결
 */

var SPREADSHEET_ID = "1U0a_qiRe7128fkV-10FtdqvVk42QQiKrglxH-rIkHxg";
var SHEET_NAME = "google_raw_data";
var HEADER_ROW = ["날짜", "캠페인ID", "캠페인명", "노출수", "클릭수", "광고비(원)", "전환수", "전환매출액"];

function main() {
  var spreadsheet = SpreadsheetApp.openById(SPREADSHEET_ID);
  var sheet = getOrCreateSheet(spreadsheet, SHEET_NAME);
  ensureHeader(sheet);
  
  // 수집 대상 기간 설정 (어제 하루 수집 기본, 필요 시 과거 특정 일자까지 수집 가능)
  // 매일 자동 실행 시에는 어제 날짜 1일치 수집
  var endDate = new Date(); 
  endDate.setDate(endDate.getDate() - 1); // 어제 날짜
  var startDate = new Date(endDate);      // 어제 날짜

  Logger.log("▶ [수집 시작] 기간: " + formatDateStr(startDate) + " ~ " + formatDateStr(endDate));
  
  // 기존 시트의 전체 데이터 읽어오기
  var lastRow = sheet.getLastRow();
  var existingMap = {}; // "날짜_캠페인ID" -> 행 번호 매핑
  
  if (lastRow > 1) {
    var fullRange = sheet.getRange(2, 1, lastRow - 1, 8).getValues();
    for (var i = 0; i < fullRange.length; i++) {
      var d = fullRange[i][0];
      var dStr = (d instanceof Date) ? formatDateStr(d) : String(d).trim();
      var cId = String(fullRange[i][1]).trim();
      if (dStr && cId) {
        existingMap[dStr + "_" + cId] = i + 2; // 시트 행 번호 (2행부터 시작)
      }
    }
  }
  
  var curr = new Date(startDate);
  var updatedCount = 0;
  var addedCount = 0;
  
  while (curr <= endDate) {
    var dateStr = formatDateStr(curr);
    var rows = collectCampaignStats(dateStr);
    
    if (rows && rows.length > 0) {
      rows.forEach(function(row) {
        var key = dateStr + "_" + String(row[1]).trim();
        if (existingMap[key]) {
          // 이미 존재하는 행이면 전체 8개 열(노출, 클릭, 광고비, 전환수, 매출액 등)을 최신 데이터로 업데이트
          var rowIdx = existingMap[key];
          sheet.getRange(rowIdx, 1, 1, 8).setValues([row]);
          updatedCount++;
        } else {
          // 신규 행이면 추가
          sheet.appendRow(row);
          addedCount++;
        }
      });
    }
    
    curr.setDate(curr.getDate() + 1);
  }
  
  // 🌟 [자동 정렬]: 헤더(1행) 제외 전체 영역을 1열(날짜) 오름차순으로 정렬
  var totalRows = sheet.getLastRow();
  if (totalRows > 1) {
    sheet.getRange(2, 1, totalRows - 1, 8).sort({ column: 1, ascending: true });
    Logger.log("✨ [정렬 완료] 1열(날짜) 기준 오름차순 정렬 완료!");
  }
  
  Logger.log("🎉 [완료] 기존 " + updatedCount + "개 행 업데이트 / 신규 " + addedCount + "개 행 추가!");
}

function collectCampaignStats(dateStr) {
  var rows = [];
  var query = [
    "SELECT",
    "  campaign.id,",
    "  campaign.name,",
    "  metrics.impressions,",
    "  metrics.clicks,",
    "  metrics.cost_micros,",
    "  metrics.conversions,",
    "  metrics.conversions_value",
    "FROM campaign",
    "WHERE segments.date = '" + dateStr + "'",
    "  AND campaign.status != 'REMOVED'",
    "  AND metrics.impressions > 0",
    "ORDER BY campaign.name"
  ].join(" ");
  
  try {
    var report = AdsApp.report(query);
    var rows_result = report.rows();
    
    while (rows_result.hasNext()) {
      var row = rows_result.next();
      var campaignId   = row["campaign.id"];
      var campaignName = row["campaign.name"];
      var impressions  = parseInt(row["metrics.impressions"]) || 0;
      var clicks       = parseInt(row["metrics.clicks"]) || 0;
      var costMicros   = parseFloat(row["metrics.cost_micros"]) || 0;
      var costKRW      = Math.round(costMicros / 1000000);
      var conversions  = Math.round(parseFloat(row["metrics.conversions"]) || 0);
      var convValue    = Math.round(parseFloat(row["metrics.conversions_value"]) || 0);
      
      rows.push([dateStr, campaignId, campaignName, impressions, clicks, costKRW, conversions, convValue]);
    }
  } catch (e) {
    Logger.log("[오류] " + dateStr + " 수집 중 에러: " + e.message);
  }
  
  return rows;
}

function formatDateStr(d) {
  var year = d.getFullYear();
  var month = ("0" + (d.getMonth() + 1)).slice(-2);
  var day = ("0" + d.getDate()).slice(-2);
  return year + "-" + month + "-" + day;
}

function getOrCreateSheet(spreadsheet, sheetName) {
  var sheet = spreadsheet.getSheetByName(sheetName);
  if (!sheet) {
    sheet = spreadsheet.insertSheet(sheetName);
  }
  return sheet;
}

function ensureHeader(sheet) {
  if (sheet.getLastRow() === 0) {
    sheet.appendRow(HEADER_ROW);
  }
}

