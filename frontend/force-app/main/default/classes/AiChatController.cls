public with sharing class AiChatController {

    @AuraEnabled
    public static Map<String,Object> runTest(String query, Integer top_k) {
        HttpRequest req = new HttpRequest();
        // replace with your ngrok or public URL
        req.setEndpoint('https://b712b658823e.ngrok-free.app'); 
        req.setMethod('POST');
        req.setHeader('Content-Type', 'application/json');
        Integer k = top_k == null ? 8 : top_k;
        req.setBody(JSON.serialize(new Map<String,Object>{ 'query'=>query, 'top_k'=>k }));
        req.setTimeout(120000);
        HttpResponse resp = new Http().send(req);
        Map<String, Object> respMap = (Map<String, Object>) JSON.deserializeUntyped(resp.getBody());
        Map<String, Object> extractedResponse = respMap.containsKey('reasoning') ? (Map<String, Object>) respMap.get('reasoning') : new Map<String, Object>();
        System.debug('Extracted response: ' + extractedResponse.keySet());
        String actionToBeTaken = (String) extractedResponse.get('suggested_action');

        if (resp.getStatusCode() >= 200 && resp.getStatusCode() < 300) {
            return new Map<String, Object>{
                'action' => actionToBeTaken
            };
        }
        throw new AuraHandledException('Test API failed: ' + resp.getStatus());
    }

}
