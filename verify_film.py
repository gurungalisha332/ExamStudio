"""Verify the Film Permits practice bank against the original comma-separated text file.
No external libraries. Source: Assignment_01_Excel-SQL.xlsx and solutions.xlsx.
The original text file is opened for reading only.
"""
import csv
import json
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path
from statistics import mean


def build(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f)
        cols = reader.fieldnames
        rows = list(reader)
    expected_cols = 'EventID EventType StartDateTime EndDateTime EnteredOn EventAgency ParkingHeld Borough CommunityBoard(s) PolicePrecinct(s) Category SubCategoryName Country ZipCode'.split()
    if cols != expected_cols:
        raise ValueError('Unexpected columns: select the original NYC_Film_Permits.txt.')
    shooting = [r for r in rows if r['EventType'] == 'Shooting Permit']
    parse = lambda value: datetime.strptime(value, '%m/%d/%Y %H:%M')
    times = [(parse(r['StartDateTime']), parse(r['EndDateTime']), parse(r['EnteredOn'])) for r in shooting]
    missing = lambda v: v.strip() in ('', 'N/A')
    invalid = lambda v: not missing(v) and not (v.isascii() and v.isdigit() and len(v) == 5)
    years = Counter((s.year, r['Borough']) for r, (s, e, entered) in zip(shooting, times))
    manhattan = [r for r in shooting if r['Borough'] == 'Manhattan']
    friday_inclusive = sum(s.date() + timedelta(days=(4-s.weekday())%7) <= e.date() for s,e,_ in times)
    friday_strict = sum(datetime.combine(s.date()+timedelta(days=(4-s.weekday())%7), datetime.min.time()) < e for s,e,_ in times)
    constant = [c for c in cols if len({r[c] for r in rows}) == 1]
    if len(constant) != 1:
        raise ValueError('Expected exactly one constant column.')
    data = [
      (1,'How many records does the table have?','number',len(rows),33502,'=COUNTA(A2:A33503)','Count populated EventID cells; exclude the header.','Do not count the header row.'),
      (2,'How many columns does the table have?','number',len(cols),14,'=COLUMNS(A1:N1)','Count the original columns, not any helper columns you add.','Use the original A:N range.'),
      (3,'How many records have a missing value for zip code?','number',sum(missing(r['ZipCode']) for r in rows),11,'=COUNTIF(N2:N33503,"N/A")+COUNTBLANK(N2:N33503)','Missing ZIP codes are represented by the text N/A in this file.','COUNTBLANK alone does not count text N/A.'),
      (4,'How many records have an invalid value for zip code? Exclude missing values.','number',sum(invalid(r['ZipCode']) for r in rows),2,'=SUMPRODUCT(--(N2:N33503<>"N/A"),--(N2:N33503<>""),--(LEN(N2:N33503)<>5))','For this dataset, both nonmissing invalid values are 83. The length check works on this file; a general ZIP validator must also check digits and any accepted ZIP+4 format.','Do not combine the 11 missing values with the 2 invalid values.'),
      (5,'Which column has the same value for each record? Provide the exact column name.','text',constant[0],'EventAgency','Create a PivotTable for each candidate column, with that field in Rows and Count of EventID in Values.','EventAgency has just one distinct value across all records.','Check whether all records have the same value, not just most of them.'),
      (6,"What is the oldest EnteredOn value? Enter YYYY-MM-DD HH:MM.",'date',min(parse(r['EnteredOn']) for r in rows).strftime('%Y-%m-%d %H:%M'),'2011-12-07 16:38','=MIN(E2:E33503)','Format the result as yyyy-mm-dd hh:mm. Excel stores dates and times as serial numbers.','Use EnteredOn, not StartDateTime.'),
      (7,"What is the newest EnteredOn value? Enter YYYY-MM-DD HH:MM.",'date',max(parse(r['EnteredOn']) for r in rows).strftime('%Y-%m-%d %H:%M'),'2018-02-09 12:46','=MAX(E2:E33503)','Format the result as yyyy-mm-dd hh:mm.','Use MAX rather than MIN.'),
      (8,'How many different event types are there?','number',len({r['EventType'] for r in rows}),4,'=ROWS(UNIQUE(B2:B33503))','Alternatively, use EventType in PivotTable Rows and count the four categories.','Count distinct event types, not event records.'),
      (9,'What is the most common event type? For questions 10–20, use only Shooting Permit records.','text',Counter(r['EventType'] for r in rows).most_common(1)[0][0],'Shooting Permit','PivotTable: EventType in Rows; Count of EventID in Values; sort descending.','The largest group contains 28,680 records.','Compare counts across event types.'),
      (10,'What is the most common category of shooting permit?','text',Counter(r['Category'] for r in shooting).most_common(1)[0][0],'Television','PivotTable: EventType filter = Shooting Permit; Category in Rows; Count of EventID in Values; sort descending.','Television has 16,731 shooting permit records.','Use Category, not SubCategoryName.'),
      (11,'How many shooting permits have been granted for student films?','number',sum(r['SubCategoryName']=='Student Film' for r in shooting),193,'=COUNTIFS(B2:B33503,"Shooting Permit",L2:L33503,"Student Film")','Apply both conditions to the full data.','Make sure the event type filter is applied.'),
      (12,'What percentage of shooting permits required approval by more than one Community Board? Round to two decimal places.','percent',round(100*sum(',' in r['CommunityBoard(s)'] for r in shooting)/len(shooting),2),7.84,'=COUNTIFS(B2:B33503,"Shooting Permit",I2:I33503,"*,*")/COUNTIF(B2:B33503,"Shooting Permit")','Format as Percentage with two decimal places. The comma indicates multiple boards in this file.','Divide by shooting permits only, not all event records.'),
      (13,'In what year did shoots in Brooklyn FIRST outnumber shoots in Manhattan? Use StartDateTime.','number',min(y for y,b in years if b=='Brooklyn' and years[y,'Brooklyn']>years[y,'Manhattan']),2017,'Helper O2: =YEAR(C2). Fill down. PivotTable: year in Rows, Borough in Columns, Count of EventID in Values, EventType filter = Shooting Permit.','Compare Brooklyn and Manhattan by year. The first is 2017; 2018 also qualifies but is a partial year.','Compare each year separately and select the first qualifying year.'),
      (14,'What percentage of Manhattan shooting permits take place on or near Broadway? Use ParkingHeld containing Broadway, rounded to the nearest percent.','percent',round(100*sum('BROADWAY' in r['ParkingHeld'].upper() for r in manhattan)/len(manhattan)),20,'=COUNTIFS(B2:B33503,"Shooting Permit",H2:H33503,"Manhattan",G2:G33503,"*Broadway*")/COUNTIFS(B2:B33503,"Shooting Permit",H2:H33503,"Manhattan")','Format as a percentage with zero decimals. This text-match proxy gives 2,356 out of 11,732 Manhattan shoots; it is not a geographic distance measure.','Use Manhattan shooting permits as the denominator, and search within the parking text.'),
      (15,'How many shooting permit applications since 2013 have been submitted from a foreign country? Use EnteredOn from 1 January 2013.','number',sum(entered.year>=2013 and r['Country']!='United States of America' for r,(_,_,entered) in zip(shooting,times)),7,'=COUNTIFS(B2:B33503,"Shooting Permit",E2:E33503,">="&DATE(2013,1,1),M2:M33503,"<>United States of America")','Filter by the application entry date and country.','Use EnteredOn, not StartDateTime, and exclude the USA.'),
      (16,'What is the average duration of a shooting permit in hours, rounded to the nearest half hour?','number',round(2*mean((e-s).total_seconds()/3600 for s,e,_ in times))/2,17,'Helper O2: =(D2-C2)*24. Fill down. Then =MROUND(AVERAGEIF(B2:B33503,"Shooting Permit",O2:O33503),0.5)','Excel date differences are in days; multiply by 24 for hours.','Calculate each duration before averaging and round to the nearest half hour.'),
      (17,'What was the duration of the shortest shoot in minutes?','number',round(min((e-s).total_seconds()/60 for s,e,_ in times)),1,'Helper O2: =(D2-C2)*1440. Fill down. Then =ROUND(MINIFS(O2:O33503,B2:B33503,"Shooting Permit"),0)','Multiply Excel day differences by 1,440 to convert them into minutes.','Check the units and restrict to shooting permits.'),
      (18,'What is the average lead time in days between entering the permit and starting a shooting permit? Round to the nearest day.','number',round(mean((s-entered).total_seconds()/86400 for s,e,entered in times)),5,'Helper O2: =C2-E2. Fill down. Then =ROUND(AVERAGEIF(B2:B33503,"Shooting Permit",O2:O33503),0)','Excel date differences are already measured in days.','Subtract EnteredOn from StartDateTime, not EndDateTime.'),
      (19,'What is the most common day of the week for a shooting permit to start? Provide the full name of the day.','text',Counter(s.strftime('%A') for s,_,_ in times).most_common(1)[0][0],'Thursday','Helper O2: =WEEKDAY(C2,2). Fill down. PivotTable: helper in Rows, Count of EventID in Values, EventType filter = Shooting Permit.','Monday = 1, Thursday = 4. Thursday has 5,596 starts.','Count by day of week, not calendar date.'),
      (20,'What percentage of shooting permits include a Friday in the start-to-end calendar date range (both dates inclusive)? Round to two decimal places.','percent',round(100*friday_inclusive/len(shooting),2),23.65,'Helper O2: =--(INT(C2)+MOD(5-WEEKDAY(INT(C2),2),7)<=INT(D2)). Fill down. Then =AVERAGEIF(B2:B33503,"Shooting Permit",O2:O33503)','Matches the supplied answer using inclusive calendar dates: 6,783 records. Requiring positive elapsed time on Friday instead gives '+str(round(100*friday_strict/len(shooting),2))+'% (6,653 records). This distinction matters for permits ending at midnight.','Check all dates spanned by the permit, not only the start weekday.')
    ]
    questions=[]
    for i, question, kind, actual, expected, method, explanation, hint in data:
        if actual != expected:
            raise ValueError(f'film-{i:02}: expected {expected!r}, got {actual!r}')
        print(f'PASS | film-{i:02} | {actual}')
        questions.append(dict(id=f'film-{i:02}',question=question,kind=kind,answer=actual,method=method,explanation=explanation,hint=hint,source=f'Assignment_01_Excel-SQL.xlsx / Excel Questions / Q{i}; solutions.xlsx'))
    return questions


def main():
    path=Path(input('Paste the path to NYC_Film_Permits.txt: ').strip().strip('"')).expanduser()
    if not path.is_file():
        raise SystemExit('File not found. Select NYC_Film_Permits.txt and try again.')
    questions=build(path)
    dest=Path(__file__).with_name('film_questions.json')
    tmp=dest.with_suffix('.tmp')
    tmp.write_text(json.dumps(questions,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    tmp.replace(dest)
    print(f'All {len(questions)} Film Permits checks passed. film_questions.json created.')
    print('Your existing SQL questions.json has not been changed.')

if __name__=='__main__':
    main()
